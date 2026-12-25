"""Nerd Fonts 變體：對 dist 主字型套用官方 font-patcher，輸出獨立的 Nerd 字型。

- 不改動主字型；Nerd 圖示（PUA BMP + Plane 15）只存在於 *NerdFont* 變體。
- 使用 --single-width-glyphs（不可用 --mono：--mono 會把 CJK 全形 1000 壓成 500）。
- 使用 --careful 避免覆寫既有 CJK/拉丁字形。
- 以明確圖示集合取代 --complete，排除授權不明（unlicensed）的 Font Logos。
- patch 後用 fontTools 校正 name 表、post.isFixedPitch、hmtx lsb = glyf xMin。
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

from .config import PipelineConfig
from .style import sync_lsb
from .build import strip_ligatures

NERD_REPO = "https://github.com/ryanoasis/nerd-fonts.git"
NERD_FAMILY_EN = "GreenMystery Mono TC Nerd Font"
NERD_FAMILY_ZH = "青玄明體 Mono TC Nerd"
NERD_PS_NAME = "GreenMysteryMonoTCNerdFont-Regular"
NERD_FILENAME = "GreenMysteryMonoTCNerdFont-Regular.ttf"


def ensure_patcher(cfg: PipelineConfig) -> Path:
    """取得 font-patcher（cache/tools/nerd-fonts，稀疏 clone 約 24MB）。"""
    repo = cfg.root / "cache" / "tools" / "nerd-fonts"
    script = repo / "font-patcher"
    glyphs = repo / "src" / "glyphs"
    if script.exists() and glyphs.exists():
        return script
    if repo.exists():
        shutil.rmtree(repo)
    subprocess.run(
        ["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", NERD_REPO, str(repo)],
        check=True,
    )
    subprocess.run(
        ["git", "-C", str(repo), "sparse-checkout", "set", "bin/scripts", "src/glyphs"],
        check=True,
    )
    if not script.exists():
        raise RuntimeError(f"font-patcher 下載失敗：{script}")
    return script


def set_nerd_names(font: TTFont, cfg: PipelineConfig) -> None:
    """修正 font-patcher 產生的名稱：保留雙語 family 與自訂 version/ID3。"""
    name = font["name"]
    stale = {1, 2, 3, 4, 5, 6, 16, 17, 18, 21, 22, 25}
    name.names = [n for n in name.names if n.nameID not in stale]
    name.setName(NERD_FAMILY_EN, 1, 3, 1, 0x409)
    name.setName(NERD_FAMILY_ZH, 1, 3, 1, 0x404)
    name.setName("Regular", 2, 3, 1, 0x409)
    name.setName("Regular", 2, 3, 1, 0x404)
    name.setName(f"{NERD_FAMILY_EN} Regular", 4, 3, 1, 0x409)
    name.setName(f"{NERD_FAMILY_ZH} Regular", 4, 3, 1, 0x404)
    name.setName(NERD_PS_NAME, 6, 3, 1, 0x409)
    name.setName(cfg.font["version"], 5, 3, 1, 0x409)
    name.setName(
        f"{cfg.font['version']};{cfg.font['vendor'].strip()};{NERD_PS_NAME}",
        3,
        3,
        1,
        0x409,
    )
    name.setName(NERD_FAMILY_EN, 16, 3, 1, 0x409)
    name.setName("Regular", 17, 3, 1, 0x409)
    name.setName(cfg.font["copyright"], 0, 3, 1, 0x409)
    name.setName(cfg.font["copyright"], 0, 3, 1, 0x404)
    name.setName(cfg.font["license_url"], 13, 3, 1, 0x409)
    name.setName(cfg.font["license_url"], 13, 3, 1, 0x404)


def build_nerd(cfg: PipelineConfig, base: Path, force: bool = False) -> Path:
    """由主字型 base 產生 dist/GreenMysteryMonoTCNerdFont-Regular.ttf。"""
    dist = cfg.root / "dist"
    out = dist / NERD_FILENAME
    if out.exists() and not force:
        return out
    if not base.exists():
        raise FileNotFoundError(f"找不到主字型 {base}，請先執行 build")

    script = ensure_patcher(cfg)
    work = cfg.root / "run" / "nerd"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)

    # font-patcher 需要 fontforge 的 Python binding。若目前直譯器沒有（例如 pip 的
    # venv/setup-python 無 python3-fontforge），改找系統 python（Debian/Ubuntu 的
    # python3-fontforge 掛在 /usr/bin/python3）。
    patcher_py = sys.executable
    try:
        import fontforge  # noqa: F401
    except ImportError:
        for cand in ("/usr/bin/python3", "python3"):
            try:
                probe = subprocess.run(
                    [cand, "-c", "import fontforge"],
                    capture_output=True,
                )
                if probe.returncode == 0:
                    patcher_py = cand
                    break
            except OSError:
                continue

    # 不用 --complete：Font Logos（unlicensed）必須排除。
    # 僅加入授權明確的圖示集合；--careful 保護原有 CJK/拉丁字形；
    # --single-width-glyphs 只讓新圖示為 500 單格，不壓縮 CJK。
    cmd = [
        patcher_py,
        str(script),
        "--codicons",
        "--fontawesome",
        "--fontawesomeext",
        "--material",
        "--octicons",
        "--pomicons",
        "--powerline",
        "--powerlineextra",
        "--powersymbols",
        "--weather",
        "--single-width-glyphs",
        "--careful",
        "--name",
        NERD_FAMILY_EN,
        "--outputdir",
        str(work),
        "--no-progressbars",
        "--quiet",
        str(base),
    ]
    subprocess.run(cmd, check=True)
    produced = sorted(work.glob("*.ttf"))
    if len(produced) != 1:
        raise RuntimeError(f"font-patcher 产出異常：{produced}")
    patched = produced[0]

    font = TTFont(str(patched))
    # 保留 fontforge 匯出的 glyph 輪廓與提示，只修正名稱/等寬旗標/lsb
    set_nerd_names(font, cfg)
    strip_ligatures(font)
    sync_lsb(font)
    font["post"].isFixedPitch = 1
    font["OS/2"].panose.bProportion = 9
    font["OS/2"].usWeightClass = 400
    font["OS/2"].achVendID = cfg.font["vendor"]
    font["head"].created = 0
    font["head"].modified = 0
    font._tableCache = {}
    dist.mkdir(parents=True, exist_ok=True)
    font.save(str(out), reorderTables=False)
    shutil.rmtree(work, ignore_errors=True)

    cm = font.getBestCmap()
    pua = sum(1 for cp in cm if 0xE000 <= cp <= 0xF8FF)
    p15 = sum(1 for cp in cm if 0xF0000 <= cp <= 0xFFFFD)
    print(
        f"[nerd] Nerd Fonts 變體 → {out} ({out.stat().st_size} bytes, "
        f"{len(font.getGlyphOrder())} glyphs, BMP PUA {pua}, Plane15 {p15})"
    )
    return out
