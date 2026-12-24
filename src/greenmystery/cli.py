"""青玄明體 Mono TC管線主程式。

用法範例：
  greenmystery fetch          # 下載 Noto Serif TC 結構源
  greenmystery source         # 實體化 + 補全字集 + 傳承字形
  greenmystery style          # 等寬 + 橫細豎粗風格配方
  greenmystery seeds          # 成對種子字形
  greenmystery hint          # ideohint 12–24ppem（需 Node + 建置 otfcc）
  greenmystery build          # subset + 命名 → dist/*.ttf / *.otf
  greenmystery screenshot     # 1× 截圖可讀性檢查
  greenmystery train          # zi2zi-JiT LoRA 微調（需 GPU，可選）
  greenmystery install        # 安裝到 ~/.local/share/fonts/greenmystery
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from .config import PipelineConfig
from . import fetch as fetch_mod
from . import source as source_mod
from . import style as style_mod
from . import seeds as seeds_mod
from . import hint as hint_mod
from . import build as build_mod
from . import screenshot as screenshot_mod
from . import prompt as prompt_mod
from . import nerd as nerd_mod


def cmd_fetch(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    fetch_mod.ensure_sources(cfg, force=getattr(args, 'force', False))
    print("[fetch] 結構源已就緒（cache/NotoSerifTC-VF.ttf, cache/NotoSerifCJK-Regular.ttc）")
    return 0


def cmd_source(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    out = source_mod.build_source(cfg, cfg.root / "cache", force=getattr(args, 'force', False))
    print(f"[source] → {out}")
    return 0


def cmd_style(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    src = cfg.root / "cache" / f"noto-tc-source-{cfg.style['source_weight']}.ttf"
    out = style_mod.apply_style(cfg, src, cfg.root / "cache" / "styled.ttf", force=getattr(args, 'force', False))
    print(f"[style] → {out}")
    return 0


def cmd_seeds(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    src = cfg.root / "cache" / f"noto-tc-source-{cfg.style['source_weight']}.ttf"
    tgt = cfg.root / "cache" / "styled.ttf"
    m = seeds_mod.build_seeds(cfg, src, tgt, force=getattr(args, 'force', False))
    if args.zi2zi:
        seeds_mod.build_zi2zi_dataset(cfg, m, force=getattr(args, 'force', False))
    print(f"[seeds] → {m}")
    return 0


def cmd_hint(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    styled = cfg.root / "cache" / "styled.ttf"
    out = cfg.root / "cache" / "hinted.ttf"
    hint_mod.run_ideohint(cfg, styled, out, blocks=max(1, args.blocks), force=getattr(args, 'force', False))
    print(f"[hint] → {out}")
    return 0


def cmd_build(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    styled = cfg.root / "cache" / ("hinted.ttf" if (cfg.root / "cache" / "hinted.ttf").exists() else "styled.ttf")
    build_mod.build(cfg, styled, charset=args.charset, full=args.full, force=getattr(args, 'force', False))
    build_mod.fonts_conf(cfg)
    return 0


def cmd_screenshot(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    font = cfg.root / "dist" / "GreenMysteryMonoTC-Regular.ttf"
    screenshot_mod.screenshot_report(cfg, font, cfg.root / "dist", force=getattr(args, 'force', False))
    return 0


def cmd_nerd(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    base = cfg.root / "dist" / "GreenMysteryMonoTC-Regular.ttf"
    out = nerd_mod.build_nerd(cfg, base, force=getattr(args, 'force', False))
    print(f"[nerd] → {out}")
    return 0


def cmd_train(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    m = cfg.root / cfg.seeds["manifest"]
    data = cfg.root / cfg.model["dataset_dir"]
    if not (data / "train").exists():
        seeds_mod.build_zi2zi_dataset(cfg, m, out_dir=data, force=getattr(args, 'force', False))
    script = cfg.root / cfg.model["zi2zi_home"] / "lora_single_gpu_finetune_jit.py"
    if not script.exists():
        raise SystemExit("請先 git clone https://github.com/kaonashi-tyc/zi2zi-JiT cache/tools/zi2zi-JiT")
    import torch  # noqa: F401
    if not torch.cuda.is_available():
        raise SystemExit("train 需要 NVIDIA GPU 且 torch.cuda.is_available()")
    cmd = [
        "python", str(script),
        "--data_path", str(data / "train"),
        "--test_npz_path", str(data / "test" / "test.npz"),
        "--output_dir", str(cfg.root / cfg.model["lora_out"]),
        "--base_checkpoint", str(cfg.root / cfg.model["checkpoint"]),
        "--model", "JiT-B/16",
        "--lora_r", str(cfg.model["lora_r"]),
        "--lora_alpha", str(cfg.model["lora_alpha"]),
        "--lora_targets", str(cfg.model["lora_targets"]),
        "--epochs", str(cfg.model["epochs"]),
        "--batch_size", str(cfg.model["batch_size"]),
        "--blr", str(cfg.model["blr"]),
        "--warmup_epochs", str(cfg.model["warmup_epochs"]),
        "--cfg", str(cfg.model["cfg"]),
        "--num_fonts", str(cfg.model["num_fonts"]),
        "--num_chars", str(cfg.model["num_chars"]),
        "--max_chars_per_font", str(cfg.model["max_chars_per_font"]),
    ]
    subprocess.run(cmd, check=True)
    print("[train] zi2zi-JiT LoRA 微調完成")
    return 0


def cmd_prompt(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    text = prompt_mod.emit(cfg, which=args.kind, lang=args.lang)
    print(text)
    # 順手存一份到 docs/
    out = cfg.root / "docs" / f"prompt-{args.kind}.md"
    out.write_text("```\n" + text + "\n```\n", encoding="utf-8")
    print(f"\n# 已存檔：{out}")
    return 0


def cmd_install(cfg: PipelineConfig, args: argparse.Namespace) -> int:
    dest = Path(cfg.install["fontconfig_dir"]).expanduser()
    dest.mkdir(parents=True, exist_ok=True)
    for f in (cfg.root / "dist").glob("GreenMysteryMonoTC-*.ttf"):
        shutil.copy(f, dest / f.name)
    for f in (cfg.root / "dist").glob(nerd_mod.NERD_FILENAME):
        shutil.copy(f, dest / f.name)
    conf = cfg.root / "dist" / "fonts.conf"
    user_conf = Path("~/.config/fontconfig/fonts.conf").expanduser()
    if args.alias:
        user_conf.parent.mkdir(parents=True, exist_ok=True)
        text = (
            '<?xml version="1.0"?>\n'
            '<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n'
            "<fontconfig>\n"
            '  <match target="pattern">\n'
            '    <test name="family" qual="any">\n'
            "      <string>monospace</string>\n"
            "    </test>\n"
            '    <edit name="family" mode="prepend_first" binding="strong">\n'
            f"      <string>{cfg.font['family_en']}</string>\n"
            "    </edit>\n"
            "  </match>\n"
            '  <match target="font">\n'
            '    <test name="family" compare="contains">\n'
            f"      <string>{cfg.font['family_en']}</string>\n"
            "    </test>\n"
            '    <edit name="spacing" mode="assign" binding="strong">\n'
            "      <int>100</int>\n"
            "    </edit>\n"
            "  </match>\n"
            "</fontconfig>\n"
        )
        user_conf.write_text(text, encoding="utf-8")
    subprocess.run(["fc-cache", "-f"], check=False)
    print(f"[install] 已安裝到 {dest}；用 omarchy font set \"{cfg.font['family_en']}\" 生效")
    return 0


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(prog="greenmystery", description=__doc__)
    parser.add_argument("--force", action="store_true", help="強制重建")
    sub = parser.add_subparsers(dest="cmd")

    for name, help_ in [
        ("fetch", "下載結構源"),
        ("source", "實體化結構源"),
        ("style", "套用風格配方"),
        ("seeds", "成對種子字形"),
        ("hint", "ideohint 12–24ppem"),
        ("build", "subset+命名→dist"),
        ("screenshot", "1× 截圖與報告"),
        ("nerd", "產生 Nerd Fonts 變體"),
        ("prompt", "反推設計提示詞（擴散模型用）"),
        ("train", "zi2zi-JiT 微調（GPU）"),
        ("install", "安裝並設定 fontconfig"),
    ]:
        p = sub.add_parser(name, help=help_)
        p.add_argument("--force", action="store_true")
        if name == "seeds":
            p.add_argument("--zi2zi", action="store_true", help="同時建立 zi2zi-JiT 資料集")
        if name == "install":
            p.add_argument("--alias", action="store_true", help="把 monospace 等 alias 指向本字型")
        if name == "hint":
            p.add_argument("--blocks", type=int, default=4, help="平行處理數（預設 4）")
        if name == "build":
            p.add_argument("--charset", choices=["big5-l1", "big5-l1l2"], default="big5-l1")
            p.add_argument("--full", action="store_true", help="產生全字集")
        if name == "screenshot":
            pass
        if name == "prompt":
            p.add_argument("--kind", choices=["short", "full", "negative", "zi2zi", "controlnet"],
                           default="full", help="提示詞種類")
            p.add_argument("--lang", choices=["en", "zh"], default="en")

    args = parser.parse_args(argv)
    cfg = PipelineConfig()
    if args.cmd is None:
        parser.print_help()
        return 1
    handlers = {
        "fetch": cmd_fetch,
        "source": cmd_source,
        "style": cmd_style,
        "seeds": cmd_seeds,
        "hint": cmd_hint,
        "build": cmd_build,
        "screenshot": cmd_screenshot,
        "nerd": cmd_nerd,
        "prompt": cmd_prompt,
        "train": cmd_train,
        "install": cmd_install,
    }
    return handlers[args.cmd](cfg, args)


if __name__ == "__main__":
    sys.exit(main())
