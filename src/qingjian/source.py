"""結構源：Noto Serif TC。

流程：
1. 將 Google Fonts 版 NotoSerifTC[wght].ttf（OFL）實體化為 source_weight。
2. 從 Noto Serif CJK TC 全字集（OFL）補入 VF 缺少的漢字（例：U+7232 爲），
   CFF→quadratic 轉換後加入 glyf / hmtx / vmtx。
3. 套用「傳承字形」碼位對照（青→靑、既→旣、為→爲）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional, Set

from fontTools.ttLib import TTCollection, TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from .config import PipelineConfig


def instantiate_source(cfg: PipelineConfig, vf: Path, weight: Optional[int] = None) -> TTFont:
    """把 NotoSerifTC VF 實體化為指定重量（default 來自設定）。"""
    w = weight if weight is not None else cfg.style["source_weight"]
    font = TTFont(str(vf))
    font = instantiateVariableFont(font, {"wght": w}, inplace=False)
    return font


def find_tc_face(ttc: Path, family: str = "Noto Serif CJK TC") -> TTFont:
    col = TTCollection(str(ttc))
    for font in col.fonts:
        name = font["name"].getDebugName(1) or ""
        if name == family:
            return font
    raise RuntimeError(f"{ttc} 中找不到 {family}")


def _cu2qu_glyph(src_font: TTFont, src_name: str, max_err: float = 1.0):
    """把 CFF 字形轉成 quadratic TrueType 字形。"""
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    pen = TTGlyphPen(None)
    src_font.getGlyphSet()[src_name].draw(Cu2QuPen(pen, max_err=max_err, reverse_direction=True))
    return pen.glyph()


def _in_han_range(cp: int) -> bool:
    return (
        (0x3400 <= cp <= 0x4DBF)
        or (0x4E00 <= cp <= 0x9FFF)
        or (0xF900 <= cp <= 0xFAFF)
        or (0x20000 <= cp <= 0x2FFFF)
    )


def merge_full_tc(cfg: PipelineConfig, font: TTFont, ttc: Path) -> int:
    """把 Noto Serif CJK TC 中、VF 缺少的漢字碼位補進 font。回傳補入數。"""
    full = find_tc_face(ttc)
    vf_cmap = font.getBestCmap()
    missing: Dict[int, str] = {
        cp: g for cp, g in full.getBestCmap().items() if cp not in vf_cmap and _in_han_range(cp)
    }

    order = list(font.getGlyphOrder())
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    vmtx = font["vmtx"]

    added = 0
    for cp, gname in sorted(missing.items()):
        new_name = f"uni{cp:04X}"
        if new_name in order:
            added += 1
            continue
        glyph = _cu2qu_glyph(full, gname)
        glyf.glyphs[new_name] = glyph
        hmtx.metrics[new_name] = (full["hmtx"][gname][0], font["head"].unitsPerEm - 30)
        vmtx.metrics[new_name] = (1000, 0)
        order.append(new_name)
        added += 1

    # 依序：先設定完整 glyph order（glyf 會被 setGlyphOrder 重置為空），再填資料
    font.setGlyphOrder(order)
    glyf.glyphOrder = order
    font["maxp"].numGlyphs = len(order)
    font["hhea"].numberOfHMetrics = len(order)
    font["vhea"].numberOfVMetrics = len(order)
    # 重建 cmap：把 merge 新增的字形（含 U+7232 爲）與原碼位一起寫回
    rebuild_cmap(font)
    font._tableCache = {}
    return added


def rebuild_post_names(font: TTFont) -> None:
    """把 post 表重建為 format 2.0，保存完整 glyph 名稱（含新增的 uniXXXX）。"""
    from fontTools.ttLib.tables._p_o_s_t import table__p_o_s_t

    order = font.getGlyphOrder()
    post = table__p_o_s_t("post")
    post.formatType = 2.0
    post.italicAngle = 0.0
    post.underlinePosition = font["post"].underlinePosition
    post.underlineThickness = font["post"].underlineThickness
    post.isFixedPitch = font["post"].isFixedPitch
    post.minMemType42 = 0
    post.maxMemType42 = 0
    post.minMemType1 = 0
    post.maxMemType1 = 0
    post.extraNames = []
    post.mapping = {}
    post.glyphOrder = order
    font["post"] = post


def _glyph_name_for_cp(font: TTFont, cp: int) -> Optional[str]:
    order = font.getGlyphOrder()
    if (0x3400 <= cp <= 0x2FFFF) or (0x4E00 <= cp <= 0x9FFF):
        name = f"uni{cp:04X}"
        if name in order:
            return name
    gid = font.getBestCmap().get(cp)
    if gid is None:
        return None
    if isinstance(gid, int) and 0 <= gid < len(order):
        return order[gid]
    if isinstance(gid, str):
        return gid
    return None


def apply_variants(cfg: PipelineConfig, font: TTFont) -> int:
    """套用傳承字形碼位對照與保留字。回傳新增的 cmap 項目數。"""
    vmap = cfg.variant_map()
    keep = cfg.keep_set()
    cmap = font["cmap"]
    unic = cmap.getcmap(3, 10) or cmap.getcmap(3, 1) or cmap.getcmap(0, 3)
    if unic is None:
        raise RuntimeError("找不到 Unicode cmap")

    added = 0
    for cp, _ in keep.items():
        # 先確保保留碼位存在（例：U+7232 爲，其字形由 merge 補入並寫入 cmap）
        if unic.cmap.get(cp) is None:
            gname = _glyph_name_for_cp(font, cp)
            if gname is not None:
                unic.cmap[cp] = gname
                added += 1

    for dst_cp, src_cp in vmap.items():
        if src_cp not in unic.cmap:
            continue
        unic.cmap[dst_cp] = unic.cmap[src_cp]
        added += 1
    return added


def rebuild_cmap(font: TTFont) -> None:
    """用單一 (3,1) Unicode BMP cmap 重建 cmap，清除舊的 gid 子表避免失對。"""
    from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

    rebuild_post_names(font)
    best = font.getBestCmap()
    glyph_order = font.getGlyphOrder()
    new = CmapSubtable.getSubtableClass(12)(12)
    new.platformID = 3
    new.platEncID = 1
    new.format = 12
    new.language = 0
    new.cmap = {}
    for cp, gid in best.items():
        if isinstance(gid, int) and 0 <= gid < len(glyph_order):
            new.cmap[cp] = glyph_order[gid]
        elif isinstance(gid, str):
            new.cmap[cp] = gid
    font["cmap"] = cmap = font["cmap"].__class__(font)
    cmap.tableVersion = 0
    cmap.tables = [new]
    cmap.numSubTables = 1


def build_source(cfg: PipelineConfig, cache: Path, force: bool = False) -> Path:
    """完整產生『結構源』：instantiate + merge + variants。

    輸出：cache/noto-tc-source-<weight>.ttf（用於後續風格配方）。
    """
    from .fetch import ensure_sources

    sources = ensure_sources(cfg, force=force)
    weight = cfg.style["source_weight"]
    out = cache / f"noto-tc-source-{weight}.ttf"
    if out.exists() and not force:
        return out

    font = instantiate_source(cfg, sources["vf"], weight)
    merged = merge_full_tc(cfg, font, sources["ttc"])
    rebuild_cmap(font)
    added = apply_variants(cfg, font)
    font.save(out, reorderTables=False)
    print(
        f"[source] 實體化 wght={weight}，補入全字集字形 {merged} 個，"
        f"傳承字形對照 {added} 組 → {out}"
    )
    return out
