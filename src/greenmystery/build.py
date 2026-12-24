"""建置與命名：把 styled（未命名）字型變成青玄明體 Mono TC。

流程：subset（big5-l1 / big5-l1l2 / full）→ 命名 → dist/*.ttf
再以 fontforge 轉出 OTF（CFF）。OTF 未含 ideohint 指令，由 FreeType autohinter 處理。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import List, Optional

from fontTools.ttLib import TTFont
from fontTools.subset import Options, Subsetter

from .config import PipelineConfig

FONT_WEIGHT = 400


def _charset_big5_l1(cfg: PipelineConfig) -> List[str]:
    """Big5 Level 1（最常用 5401 字）+ 拉丁 + 標點 + 種子字 + GB2312 常用簡體。"""
    chars = set()
    for hi in range(0xA1, 0xFA):
        for lo in list(range(0x40, 0x7F)) + list(range(0xA1, 0xFF)):
            try:
                ch = bytes([hi, lo]).decode("big5")
            except UnicodeDecodeError:
                continue
            if ch.isprintable():
                chars.add(ch)
    # GB2312 Level 1（簡體常用 3755 字），讓簡體碼位也保留在子集內
    for hi in range(0xB0, 0xF8):
        for lo in range(0xA1, 0xFF):
            try:
                ch = bytes([hi, lo]).decode("gb2312")
            except UnicodeDecodeError:
                continue
            if ch.isprintable():
                chars.add(ch)
    # 半形 / 全形拉丁與標點
    for cp in list(range(0x20, 0x7F)) + list(range(0xA0, 0x300)) + list(range(0x3000, 0x3040)):
        try:
            chars.add(chr(cp))
        except ValueError:
            continue
    # 種子與傳承字形
    seed_text = (cfg.root / cfg.seeds["chars"]).read_text(encoding="utf-8")
    chars.update(seed_text)
    chars.update("靑旣爲青既為")
    return sorted(chars)


def subset_font(font: TTFont, unicodes: set) -> TTFont:
    opt = Options()
    opt.name_IDs = ["*"]
    opt.name_legacy = True
    opt.name_languages = ["*"]
    opt.layout_features = ["*"]
    opt.recommended_glyphs = True
    opt.glyph_names = True
    opt.notdef_outline = True
    opt.recalc_bounds = True
    ss = Subsetter(options=opt)
    cps = {cp if isinstance(cp, int) else ord(cp) for cp in unicodes}
    ss.populate(unicodes=cps)
    ss.subset(font)
    return font


def set_names(font: TTFont, cfg: PipelineConfig) -> None:
    f = cfg.font
    font["name"].setName(f["family_en"], 1, 3, 1, 0x409)
    font["name"].setName(f["family_zh"], 1, 3, 1, 0x404)
    font["name"].setName("Regular", 2, 3, 1, 0x409)
    font["name"].setName("Regular", 2, 3, 1, 0x404)
    font["name"].setName(f["family_en"] + " Regular", 4, 3, 1, 0x409)
    font["name"].setName(f["family_zh"] + " Regular", 4, 3, 1, 0x404)
    font["name"].setName(f["ps_name"], 6, 3, 1, 0x409)
    font["name"].setName(f["copyright"], 0, 3, 1, 0x409)
    font["name"].setName(f["copyright"], 0, 3, 1, 0x404)
    font["name"].setName(f["family_en"], 16, 3, 1, 0x409)
    font["name"].setName("Regular", 17, 3, 1, 0x409)
    font["name"].setName(f["version"], 5, 3, 1, 0x409)
    font["name"].setName(f"{f['version']};{f['vendor'].strip()};{f['ps_name']}", 3, 3, 1, 0x409)
    font["name"].setName(f["license_url"], 13, 3, 1, 0x409)
    font["name"].setName(f["license_url"], 13, 3, 1, 0x404)
    font["OS/2"].usWeightClass = FONT_WEIGHT
    font["OS/2"].achVendID = f["vendor"]
    font["head"].created = 0
    font["head"].modified = 0


def build(
    cfg: PipelineConfig,
    styled: Path,
    charset: str = "big5-l1",
    full: bool = False,
    force: bool = False,
) -> List[Path]:
    dist = cfg.root / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    outs: List[Path] = []

    for name in (["big5-l1l2", "full"] if full else [charset]):
        unicodes: set
        if name == "full":
            src_font = TTFont(str(styled))
            unicodes = set(src_font.getBestCmap())
        elif name == "big5-l1l2":
            unicodes = set(_charset_big5_l1(cfg))
            # 加上 Big5 Level 2
            for hi in range(0xA1, 0xFA):
                for lo in list(range(0x40, 0x7F)) + list(range(0xA1, 0xFF)):
                    try:
                        ch = bytes([hi, lo]).decode("big5")
                    except UnicodeDecodeError:
                        continue
                    if ch.isprintable():
                        unicodes.add(ch)
        else:
            unicodes = set(_charset_big5_l1(cfg))

        font = TTFont(str(styled))
        font = subset_font(font, unicodes)
        set_names(font, cfg)
        ttf_name = f"GreenMysteryMonoTC-{name.upper()}.ttf" if name != "big5-l1" else "GreenMysteryMonoTC-Regular.ttf"
        ttf_path = dist / ttf_name
        font.save(ttf_path, reorderTables=False)
        outs.append(ttf_path)

        otf_path = dist / ttf_name.replace(".ttf", ".otf")
        pe = cfg.root / "run" / "otf2ttf_convert.pe"
        pe.parent.mkdir(parents=True, exist_ok=True)
        pe.write_text(
            f'Open("{ttf_path}")\n'
            f'Generate("{otf_path}", "", 0x100)\n'
            "Quit()\n",
            encoding="utf-8",
        )
        subprocess.run(["fontforge", "-script", str(pe)], check=True)
        outs.append(otf_path)
        print(f"[build] {name}: {ttf_path} ({ttf_path.stat().st_size} bytes), {otf_path} ({otf_path.stat().st_size} bytes)")

    return outs


def fonts_conf(cfg: PipelineConfig) -> Path:
    conf = cfg.root / "dist" / "fonts.conf"
    conf.write_text(
        "<?xml version=\"1.0\"?>\n"
        "<!DOCTYPE fontconfig SYSTEM \"fonts.dtd\">\n"
        "<fontconfig>\n"
        f"  <dir>{cfg.root / 'dist'}</dir>\n"
        "  <include ignore_missing=\"yes\">/etc/fonts/fonts.conf</include>\n"
        "  <match target=\"font\">\n"
        "    <test name=\"family\" compare=\"contains\">\n"
        f"      <string>{cfg.font['family_en']}</string>\n"
        "    </test>\n"
        "    <edit name=\"spacing\" mode=\"assign\" binding=\"strong\">\n"
        "      <int>100</int>\n"
        "    </edit>\n"
        "  </match>\n"
        "</fontconfig>\n",
        encoding="utf-8",
    )
    return conf
