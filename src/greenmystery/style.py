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

# 韓文諺文：一律視為全形（1000）在等寬格內呈現。
HANGUL_RANGES = [
    (0x1100, 0x11FF),  # Hangul Jamo
    (0x3130, 0x318F),  # Hangul Compatibility Jamo
    (0xA960, 0xA97F),  # Hangul Jamo Extended-A
    (0xAC00, 0xD7A3),  # Hangul Syllables
    (0xD7B0, 0xD7FF),  # Hangul Jamo Extended-B
    (0xFFA0, 0xFFDC),  # Halfwidth Hangul（Noto KR 內為全形輪廓，統一當全形處理）
]


def _is_cjk(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in CJK_RANGES)


def _is_hangul(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in HANGUL_RANGES)


def _is_full_cp(cp: int) -> bool:
    """全形/雙格寬度碼位：CJK/假名/諺文等，advance 固定 1000。"""
    return _is_cjk(cp) or _is_hangul(cp)


def normalize_fullwidth_hangul(font: TTFont, cfg: PipelineConfig) -> None:
    """把 Noto KR 的 966 格諺文字形平移到 1000 全形格中央並改 advance=1000。

    只做水平平移 (full - adv)/2，不改輪廓比例；多個碼位共用同一字形時只做一次。
    """
    full = cfg.font["advance_full"]
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    cmap = font.getBestCmap()
    seen = set()
    for cp, gname in cmap.items():
        if not _is_hangul(cp) or gname in seen or gname not in glyf:
            continue
        seen.add(gname)
        adv, lsb = hmtx.metrics[gname]
        if adv == 0 or adv == full:
            continue
        glyph = glyf[gname]
        if glyph.numberOfContours == 0:
            hmtx.metrics[gname] = (full, lsb)
            continue
        dx = (full - adv) / 2.0
        pen = TTGlyphPen(None)
        tr = TransformPen(pen, (1, 0, 0, 1, dx, 0))
        glyph.draw(tr, glyf)
        new_glyph = pen.glyph()
        glyf.glyphs[gname] = new_glyph
        new_glyph.recalcBounds(glyf)
        hmtx.metrics[gname] = (full, int(new_glyph.xMin) if hasattr(new_glyph, "xMin") else lsb)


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
        if advance == 0:
            # 零寬組合記號（如 U+3099/U+309A 濁點）維持 0 寬
            continue
        if _is_full_cp(cp) or advance >= full:
            hmtx.metrics[gname] = (full, hmtx[gname][1])
        elif cp < 0x2000 or advance < half:
            # 半形（Latin、半形假名、標點等）一律 500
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
    glyph.draw(tr, glyf)
    glyf.glyphs[gname] = pen.glyph()
    # 縮放後 xMin 已改變，同步 hmtx lsb = xMin，避免 FreeType 水平位移
    b = _glyph_bounds(glyf, gname)
    if b is not None:
        adv = font["hmtx"].metrics[gname][0]
        font["hmtx"].metrics[gname] = (adv, int(round(b[0])))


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
        # 粗細一致化：窄字母（I/J）的主豎筆因水平壓縮影響最小而偏粗，
        # 將它們的目標寬度因子設更小，讓主豎筆與 E/F/L/T 一致。
        if cp in (0x49, 0x4A):   # I, J
            factor = 0.40 if cp == 0x49 else 0.46
            sx = min(1.0, (half * factor) / w)
        xmid = (xmin + xmax) / 2
        pen = TTGlyphPen(None)
        tr = TransformPen(pen, (sx, 0, 0, 1.0, half / 2 - xmid * sx, 0))
        glyph.draw(tr, glyf)
        glyf.glyphs[gname] = pen.glyph()
        # 縮放後重新置中對稱側軸（避免 460 寬字形貼左側）
        b = _glyph_bounds(glyf, gname)
        if b is not None:
            hmtx.metrics[gname] = (half, int(round(b[0])))


def restyle(font: TTFont, cfg: PipelineConfig) -> None:
    """套用橫細豎粗與三角襯線配方。"""
    sx = cfg.style["sx"]
    sy = cfg.style["sy"]
    cmap = font.getBestCmap()
    # 以字形為單位只縮放一次（多個碼位可能共用同一字形，例如 青/靑）
    scaled = {cmap[cp] for cp in cmap if _is_full_cp(cp)}
    for gname in scaled:
        scale_glyph(font, gname, sx, sy)
    # 其他全形符號（如 U+3000 全形空格）也只縮一次
    for gname in set(cmap.values()):
        if gname in scaled or gname not in font["glyf"].glyphs:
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


def latin_from_courier(font: TTFont, cfg: PipelineConfig, courier: Path) -> int:
    """把拉丁/數字/半形標點的字形輪廓換成 Courier Prime（OFL，打字機風格）。

    不複製受版權的 Courier New 輪廓；Courier Prime 是 OFL 1.1 的原創打字機等寬字體，
    天生 advance = 0.6em、均勻方形襯線，正是「Courier 風格拉丁」的開源結構源。
    回傳替換的字形數。
    """
    src = TTFont(str(courier))
    src_glyf = src["glyf"]
    src_hmtx = src["hmtx"]
    src_cmap = src.getBestCmap()
    src_order = src.getGlyphOrder()

    scale = font["head"].unitsPerEm / src["head"].unitsPerEm   # 1000/2048
    # Courier Prime advance 天生 0.6em（1228 @2048 = 600 @1000）。半形格是 500，
    # 需水平再縮 500/600=0.833，否則輪廓溢出。fit_x 是「整體水平係數」。
    src_adv = src_hmtx[src_order[0]][0] * scale   # 約 600
    fit_x = scale * (cfg.font["advance_half"] / src_adv)

    glyf = font["glyf"]
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]

    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    def draw_decomposed(glyf_table, name, pen, dx, dy):
        """递归展开 composite glyph 到 pen（处理 i/j/quotedbl 的元件平移）。"""
        glyph = glyf_table[name]
        if glyph.isComposite():
            for c in glyph.components:
                draw_decomposed(glyf_table, c.glyphName, pen, dx + c.x, dy + c.y)
        else:
            # 非等向：水平 fit_x（縮到 500 格內），垂直 scale（2048->1000）
            tp = TransformPen(pen, (fit_x, 0, 0, scale, dx * fit_x, dy * scale))
            glyph.draw(tp, glyf_table)

    replaced = 0
    for cp, gname in list(cmap.items()):
        if cp >= 0x2000:
            continue  # 只換半形
        if cp in src_cmap:
            src_name = src_cmap[cp]
        else:
            # glyph 名稱一致的話直接用（如 zero/period/comma）
            src_name = gname if gname in src_order else None
        if not src_name or src_name not in src_glyf:
            continue
        glyph = src_glyf[src_name]
        if glyph.numberOfContours == 0:
            continue
        # 展開 composite（含元件平移）並縮放；最後水平置中到半形格中心 250
        rec = RecordingPen()
        draw_decomposed(src_glyf, src_name, rec, 0, 0)
        from fontTools.pens.boundsPen import BoundsPen

        tmp = TTGlyphPen(src_glyf)
        for op, args in rec.value:
            if op == "moveTo":
                tmp.moveTo(*args)
            elif op == "lineTo":
                tmp.lineTo(*args)
            elif op == "curveTo":
                tmp.curveTo(*args)
            elif op == "qCurveTo":
                tmp.qCurveTo(*args)
            elif op == "closePath":
                tmp.closePath()
        cand = tmp.glyph()
        bp = BoundsPen(glyf)
        cand.draw(bp, glyf)
        if bp.bounds:
            w = bp.bounds[2] - bp.bounds[0]
            dx_center = (cfg.font["advance_half"] - w) / 2 - bp.bounds[0]
            # 把已畫好的輪廓再平移 dx_center 置中
            pen = TTGlyphPen(glyf)
            t = TransformPen(pen, (1, 0, 0, 1, dx_center, 0))
            for op, args in rec.value:
                if op == "moveTo":
                    t.moveTo(*args)
                elif op == "lineTo":
                    t.lineTo(*args)
                elif op == "curveTo":
                    t.curveTo(*args)
                elif op == "qCurveTo":
                    t.qCurveTo(*args)
                elif op == "closePath":
                    t.closePath()
            glyf.glyphs[gname] = pen.glyph()
        else:
            glyf.glyphs[gname] = cand
        # 等寬：所有半形 advance 統一 500（glyph 輪廓已在 dx_center 置中）
        new_glyph = glyf.glyphs[gname]
        new_glyph.recalcBounds(glyf)
        hmtx.metrics[gname] = (cfg.font["advance_half"], int(new_glyph.xMin))
        replaced += 1
    print(f"[style] 拉丁/數字/標點已替換為 Courier Prime 風格：{replaced} 個字形")
    return replaced


def sync_lsb(font: TTFont) -> None:
    """讓所有字形的 hmtx lsb 等於 glyf xMin（避免 FreeType 水平位移）。"""
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    for gname in font.getGlyphOrder():
        g = glyf[gname]
        if g.numberOfContours == 0:
            continue
        g.recalcBounds(glyf)
        if not hasattr(g, "xMin"):
            continue
        adv, lsb = hmtx.metrics[gname]
        if lsb != g.xMin:
            hmtx.metrics[gname] = (adv, int(g.xMin))


def apply_style(cfg: PipelineConfig, src: Path, out: Path, force: bool = False) -> Path:
    if out.exists() and not force:
        return out
    font = TTFont(str(src))
    font["glyf"].glyphOrder = list(font.getGlyphOrder())
    normalize_fullwidth_hangul(font, cfg)
    restyle(font, cfg)
    make_halfwidth_advance(cfg, font, dict(font.getBestCmap()))
    courier = cfg.root / cfg.style.get("latin_source", "cache/latin/CourierPrime-Regular.ttf")
    courier_used = False
    if courier.exists():
        courier_used = latin_from_courier(font, cfg, courier) > 0
    if not courier_used:
        # 沒有 Courier 來源時才做水平壓縮（避免 Courier 等寬字形被二次壓窄）
        latin_condense(font, cfg)
    set_mono_metrics(cfg, font)
    sync_lsb(font)
    font._tableCache = {}
    font.save(out, reorderTables=False)
    print(f"[style] 套用風格配方 → {out}")
    return out
