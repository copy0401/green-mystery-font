"""字型風格配方：把結構源變成青玄明體 Mono TC。

三步：
1. 等寬化：半形 500、全形 1000（CJK:Latin = 2:1），全形置中；全形格內縮放至 0.94。
2. 橫細豎粗：水平縮放 sx、垂直縮放 sy（對字形格中心），配合較重母版。
3. 螢幕優化：isFixedPitch=1（fontconfig spacing=100）、panose mono、
   OS/2 行高、gasp symmetric/true。
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Set

from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

from .config import PipelineConfig

CJK_RANGES = [
    (0x2E80, 0x2FFF), (0x3000, 0x30FF), (0x3100, 0x312F), (0x3190, 0x31BF),
    (0x3300, 0x9FFF), (0xF900, 0xFAFF), (0x20000, 0x2FFFF),
]


def _is_cjk(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in CJK_RANGES)


def _glyph_names(cmap: Dict[int, str]) -> Set[str]:
    return set(cmap.values())


def make_halfwidth_advance(cfg: PipelineConfig, font: TTFont, out_cmap: Dict[int, str]) -> None:
    """把所有半形（非全形）碼位統一設為 500 advance。"""
    half = cfg.font["advance_half"]
    full = cfg.font["advance_full"]
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    order = font.getGlyphOrder()
    for cp, gname in out_cmap.items():
        advance = hmtx[gname][0]
        if cp < 0x2000:
            # 半形（Latin、標點等）一律 500
            hmtx.metrics[gname] = (half, hmtx[gname][1])
        elif advance < half:
            hmtx.metrics[gname] = (half, hmtx[gname][1])
    # 把所有 advance 收斂到 {half, full}
    for gname, (adv, lsb) in list(hmtx.metrics.items()):
        if adv == 0 or adv == half or adv == full:
            continue
        hmtx.metrics[gname] = (full if adv >= full else half, lsb)
    font["hhea"].advanceWidthMax = full


def _glyph_bounds(glyf, gname: str):
    from fontTools.pens.boundsPen import BoundsPen

    pen = BoundsPen(glyf)
    glyf[gname].draw(pen, glyf)
    return pen.bounds


def scale_glyph(font: TTFont, gname: str, sx: float, sy: float) -> None:
    """對字形格中心做非等向縮放（sx 會加/減垂直筆畫、sy 會減/加水平筆畫）。"""
    glyf = font["glyf"]
    if gname not in glyf:
        return
    glyph = glyf[gname]
    if glyph.numberOfContours == 0:
        return
    bounds = _glyph_bounds(glyf, gname)
    if bounds is None:
        return
    xmin, ymin, xmax, ymax = bounds
    cx = (xmin + xmax) / 2
    cy = (ymin + ymax) / 2
    pen = TTGlyphPen(None)
    tr = TransformPen(pen, (sx, 0, 0, sy, cx * (1 - sx), cy * (1 - sy)))
    glyph.draw(pen, glyf)
    glyf.glyphs[gname] = pen.glyph()


def latin_condense(font: TTFont, cfg: PipelineConfig) -> None:
    """半形拉丁/標點：水平收縮並置中，避免小字距過窄。"""
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    cmap = font.getBestCmap()
    full = cfg.font["advance_full"]
    half = cfg.font["advance_half"]
    for cp, gname in cmap.items():
        if cp >= 0x2000 and _is_cjk(cp):
            continue
        if gname not in glyf:
            continue
        if hmtx[gname][0] != half:
            continue
        glyph = glyf[gname]
        if glyph.numberOfContours == 0:
            continue
        bounds = _glyph_bounds(glyf, gname)
        if bounds is None:
            continue
        xmin, ymin, xmax, ymax = bounds
        w = xmax - xmin
        if w <= 0:
            continue
        # 目標寬度：半形格內保留約 0.72（大寫 0.60、數字 0.78、標點 0.60），
        # 避免 12px 小字時拉丁字母擠在一起
        factor = 0.72
        if 0x41 <= cp <= 0x5A:      # 大寫
            factor = 0.60
        elif 0x30 <= cp <= 0x39:    # 數字
            factor = 0.78
        elif (
            0x21 <= cp <= 0x2F
            or 0x3A <= cp <= 0x40
            or 0x5B <= cp <= 0x60
            or 0x7B <= cp <= 0x7E
        ):
            factor = 0.60            # 標點
        sx = min(1.0, (half * factor) / w)
        xmid = (xmin + xmax) / 2
        pen = TTGlyphPen(None)
        tr = TransformPen(pen, (sx, 0, 0, 1.0, half / 2 - xmid * sx, 0))
        glyph.draw(tr, glyf)
        glyf.glyphs[gname] = pen.glyph()
        # 縮放後重新置中對稱側軸（避免 460 寬字形貼左側）
        b = _glyph_bounds(glyf, gname)
        if b is not None:
            new_lsb = int((half - (b[2] - b[0])) / 2)
            hmtx.metrics[gname] = (half, new_lsb)


def restyle(font: TTFont, cfg: PipelineConfig) -> None:
    """套用橫細豎粗與三角襯線配方。"""
    sx = cfg.style["sx"]
    sy = cfg.style["sy"]
    cmap = font.getBestCmap()
    full_cps = {cp for cp in cmap if _is_cjk(cp)}
    for cp in full_cps:
        scale_glyph(font, cmap[cp], sx, sy)
    # 拉丁全形對照（如 U+3000 全形空格）維持全形不縮
    for gname in set(cmap.values()):
        if gname not in font["glyf"].glyphs:
            continue
        advance = font["hmtx"][gname][0]
        if advance >= cfg.font["advance_full"]:
            scale_glyph(font, gname, sx, sy)


def set_mono_metrics(cfg: PipelineConfig, font: TTFont) -> None:
    """等寬 + spacing=100 + 螢幕行高。"""
    font["post"].isFixedPitch = 1
    os2 = font["OS/2"]
    os2.panose.bProportion = 9  # Monospaced
    os2.panose.bFamilyType = 2  # Latin Text
    os2.panose.bSerifStyle = 4  # Old Style Serif
    os2.sTypoAscender = cfg.font.get("ascent", 880)
    os2.sTypoDescender = cfg.font.get("descent", -120)
    os2.sTypoLineGap = cfg.font.get("linegap", 0)
    os2.usWinAscent = max(os2.usWinAscent, cfg.font.get("ascent", 880) + 100)
    os2.usWinDescent = max(os2.usWinDescent, abs(cfg.font.get("descent", -120)) + 80)
    os2.xAvgCharWidth = cfg.font["advance_full"]
    hhea = font["hhea"]
    hhea.ascent = cfg.font.get("ascent", 880)
    hhea.descent = cfg.font.get("descent", -120)
    hhea.lineGap = cfg.font.get("linegap", 0)
    font["head"].macStyle = (font["head"].macStyle & ~0x3) | 0x0
    # gasp：symmetric + gridfit
    if "gasp" not in font:
        from fontTools.ttLib.tables._g_a_s_p import table__g_a_s_p

        font["gasp"] = table__g_a_s_p(font)
    font["gasp"].gaspRange = {0xFFFF: 15}


def apply_style(cfg: PipelineConfig, src: Path, out: Path, force: bool = False) -> Path:
    if out.exists() and not force:
        return out
    font = TTFont(str(src))
    font["glyf"].glyphOrder = list(font.getGlyphOrder())
    restyle(font, cfg)
    make_halfwidth_advance(cfg, font, dict(font.getBestCmap()))
    latin_condense(font, cfg)
    set_mono_metrics(cfg, font)
    font._tableCache = {}
    font.save(out, reorderTables=False)
    print(f"[style] 套用風格配方 → {out}")
    return out
