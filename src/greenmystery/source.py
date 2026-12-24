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
from fontTools.pens.ttGlyphPen import TTGlyphPen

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


HANGUL_RANGES = [
    (0x1100, 0x11FF),  # Hangul Jamo
    (0x3130, 0x318F),  # Hangul Compatibility Jamo
    (0xA960, 0xA97F),  # Hangul Jamo Extended-A
    (0xAC00, 0xD7A3),  # Hangul Syllables
    (0xD7B0, 0xD7FF),  # Hangul Jamo Extended-B
    (0xFFA0, 0xFFDC),  # Halfwidth Hangul
]


def _is_hangul(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in HANGUL_RANGES)


def _merge_missing_from_face(
    font: TTFont, src: TTFont, missing: Dict[int, str]
) -> int:
    """把 src(CFF) 的 missing 碼位以 quadratic 輪廓加入 font，回傳加入數。"""
    order = list(font.getGlyphOrder())
    order_set = set(order)
    glyf = font["glyf"]
    hmtx = font["hmtx"]
    vmtx = font["vmtx"]
    src_hmtx = src["hmtx"]

    added = 0
    for cp, gname in sorted(missing.items()):
        new_name = f"uni{cp:04X}"
        if new_name in order_set:
            # 名稱已存在（由 rebuild_cmap 的 uniXXXX 自動對應處理）
            added += 1
            continue
        glyph = _cu2qu_glyph(src, gname)
        if glyph.numberOfContours > 0:
            glyph.recalcBounds(glyf)
            lsb = int(glyph.xMin)
        else:
            lsb = 0
        glyf.glyphs[new_name] = glyph
        hmtx.metrics[new_name] = (src_hmtx[gname][0], lsb)
        vmtx.metrics[new_name] = (1000, 0)
        order.append(new_name)
        order_set.add(new_name)
        added += 1

    # 更新完整 glyph order；setGlyphOrder 會同步 glyf 的 glyphOrder
    font.setGlyphOrder(order)
    glyf.glyphOrder = order
    font["maxp"].numGlyphs = len(order)
    font["hhea"].numberOfHMetrics = len(order)
    font["vhea"].numberOfVMetrics = len(order)
    font._tableCache = {}
    return added


def merge_full_tc(cfg: PipelineConfig, font: TTFont, ttc: Path) -> int:
    """把 Noto Serif CJK TC 中、VF 缺少的漢字碼位補進 font。回傳補入數。"""
    full = find_tc_face(ttc)
    vf_cmap = font.getBestCmap()
    missing: Dict[int, str] = {
        cp: g for cp, g in full.getBestCmap().items() if cp not in vf_cmap and _in_han_range(cp)
    }
    return _merge_missing_from_face(font, full, missing)


def merge_full_kr(cfg: PipelineConfig, font: TTFont, ttc: Path) -> int:
    """把 Noto Serif CJK KR 的諺文（音節、Jamo、相容 Jamo、半形）補進 font。

    TC face 本身沒有諺文音節；KR face 有完整 11,172 音節與 Jamo，屬 OFL 1.1。
    """
    kr = find_tc_face(ttc, "Noto Serif CJK KR")
    have = font.getBestCmap()
    missing: Dict[int, str] = {
        cp: g for cp, g in kr.getBestCmap().items() if cp not in have and _is_hangul(cp)
    }
    return _merge_missing_from_face(font, kr, missing)


def apply_variants(cfg: PipelineConfig, font: TTFont) -> int:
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
    # 把 glyph order 中所有 uniXXXX/uniXXXXX 命名的字形自動寫入 cmap
    # （merge_full_tc 新增的字形因此能正確對應碼位；
    #   BMP=uni+4hex(7字)，SIP=uni+5hex(8字)，皆由 format 12 支援）
    for gname in glyph_order:
        if gname.startswith("uni") and 4 <= len(gname) - 3 <= 5:
            try:
                cp = int(gname[3:], 16)
            except ValueError:
                continue
            if cp <= 0x2FFFF and cp not in new.cmap:
                new.cmap[cp] = gname
    font["cmap"] = cmap = font["cmap"].__class__(font)
    cmap.tableVersion = 0
    cmap.tables = [new]
    cmap.numSubTables = 1


# 常用簡轉繁對照（簡體碼位 → 繁體碼位）。
# 讓簡體輸入顯示 TC 明體字形（目標：簡體也是「新細明體-like」明體輪廓）。
S2T_MAP: dict[int, int] = {}


def _load_s2t_map():
    """從簡體 → 繁體建立簡轉繁映射（涵蓋常用差異字）。"""
    if S2T_MAP:
        return
    pairs = [
        ("国", "國"), ("学", "學"), ("习", "習"), ("问", "問"), ("题", "題"),
        ("电", "電"), ("脑", "腦"), ("湾", "灣"), ("络", "絡"), ("软", "軟"),
        ("简", "簡"), ("体", "體"), ("马", "馬"), ("鸟", "鳥"), ("鱼", "魚"),
        ("龙", "龍"), ("龟", "龜"), ("发", "發"), ("关", "關"), ("开", "開"),
        ("门", "門"), ("书", "書"), ("车", "車"), ("长", "長"), ("风", "風"),
        ("飞", "飛"), ("东", "東"), ("乐", "樂"), ("语", "語"), ("说", "說"),
        ("话", "話"), ("认", "認"), ("识", "識"), ("这", "這"), ("个", "個"),
        ("时", "時"), ("间", "間"), ("对", "對"), ("错", "錯"), ("现", "現"),
        ("进", "進"), ("过", "過"), ("还", "還"), ("给", "給"), ("经", "經"),
        ("线", "線"), ("纸", "紙"), ("级", "級"), ("纪", "紀"), ("红", "紅"),
        ("县", "縣"), ("乡", "鄉"), ("区", "區"), ("办", "辦"), ("帮", "幫"),
        ("华", "華"), ("会", "會"), ("亿", "億"), ("们", "們"), ("价", "價"),
        ("传", "傳"), ("伤", "傷"), ("务", "務"), ("医", "醫"), ("单", "單"),
        ("号", "號"), ("园", "園"), ("圆", "圓"), ("场", "場"), ("声", "聲"),
        ("处", "處"), ("备", "備"), ("复", "復"), ("头", "頭"), ("妇", "婦"),
        ("孙", "孫"), ("宁", "寧"), ("宝", "寶"), ("实", "實"), ("写", "寫"),
        ("宽", "寬"), ("审", "審"), ("导", "導"), ("尔", "爾"), ("层", "層"),
        ("业", "業"), ("义", "義"), ("旧", "舊"), ("条", "條"), ("来", "來"),
        ("两", "兩"), ("亩", "畝"), ("万", "萬"), ("历", "歷"), ("压", "壓"),
        ("厌", "厭"), ("厅", "廳"), ("卫", "衛"), ("边", "邊"), ("远", "遠"),
        ("迟", "遲"), ("运", "運"), ("选", "選"), ("适", "適"), ("邓", "鄧"),
        ("邮", "郵"), ("邻", "鄰"), ("郑", "鄭"), ("钱", "錢"), ("钟", "鐘"),
        ("钢", "鋼"), ("铁", "鐵"), ("银", "銀"), ("铜", "銅"), ("锁", "鎖"),
        ("钉", "釘"), ("链", "鏈"), ("饭", "飯"), ("饮", "飲"), ("馆", "館"),
        ("饼", "餅"), ("饱", "飽"), ("饿", "餓"), ("馋", "饞"), ("饺", "餃"),
        ("面", "麵"), ("麦", "麥"), ("鲜", "鮮"), ("鸡", "雞"), ("鸭", "鴨"),
        ("鹅", "鵝"), ("鸽", "鴿"), ("凤", "鳳"), ("岗", "崗"), ("岛", "島"),
        ("峡", "峽"), ("岭", "嶺"), ("屿", "嶼"), ("报", "報"), ("枫", "楓"),
        ("楼", "樓"), ("桥", "橋"), ("检", "檢"), ("档", "檔"), ("样", "樣"),
        ("树", "樹"), ("桩", "樁"), ("横", "橫"), ("机", "機"), ("权", "權"),
        ("杀", "殺"), ("杂", "雜"), ("态", "態"), ("总", "總"), ("戏", "戲"),
        ("战", "戰"), ("户", "戶"), ("礼", "禮"), ("祸", "禍"), ("视", "視"),
        ("观", "觀"), ("规", "規"), ("觉", "覺"), ("览", "覽"), ("见", "見"),
        ("设", "設"), ("词", "詞"), ("诗", "詩"), ("课", "課"), ("讲", "講"),
        ("请", "請"), ("许", "許"), ("论", "論"), ("调", "調"), ("谈", "談"),
        ("读", "讀"), ("谢", "謝"), ("询", "詢"), ("证", "證"), ("误", "誤"),
        ("诺", "諾"), ("谋", "謀"), ("试", "試"), ("诚", "誠"), ("该", "該"),
        ("详", "詳"), ("诸", "諸"), ("贝", "貝"), ("负", "負"), ("财", "財"),
        ("贡", "貢"), ("贤", "賢"), ("败", "敗"), ("账", "賬"), ("购", "購"),
        ("贵", "貴"), ("货", "貨"), ("质", "質"), ("费", "費"), ("资", "資"),
        ("赋", "賦"), ("赏", "賞"), ("赛", "賽"), ("赞", "贊"), ("赠", "贈"),
        ("赵", "趙"), ("超", "超"), ("趋", "趨"), ("越", "越"), ("赶", "趕"),
        ("跃", "躍"), ("践", "踐"), ("轮", "輪"), ("轻", "輕"), ("转", "轉"),
        ("轴", "軸"), ("载", "載"), ("辆", "輛"), ("输", "輸"), ("辅", "輔"),
        ("辙", "轍"), ("辞", "辭"), ("达", "達"), ("迁", "遷"), ("迈", "邁"),
        ("遗", "遺"), ("遥", "遙"), ("顯", "顯"), ("验", "驗"), ("验", "驗"),
        ("环", "環"), ("现", "現"), ("规", "規"), ("效", "效"),
    ]
    for s, t in pairs:
        so, to = ord(s), ord(t)
        if so != to:
            S2T_MAP[so] = to


def apply_s2t(font: TTFont) -> int:
    """簡體碼位保留。

    簡體顯示「類似細明體」的明體風格簡體字形：Noto Serif TC 全字集內建簡體碼位
    （国/学/问/题 等）本身就是明體（serif）風格，直接保留即可，不需轉繁也不需 SC。
    此處只確保簡體碼位存在於 cmap（若缺則略過），回傳存在的簡體碼位數。
    """
    _load_s2t_map()
    cmap = font["cmap"]
    unic = cmap.getcmap(3, 10) or cmap.getcmap(3, 1) or cmap.getcmap(0, 3)
    if unic is None:
        return 0
    count = 0
    for s_cp in S2T_MAP.keys():
        if s_cp in unic.cmap:
            count += 1
    return count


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
    merged_kr = merge_full_kr(cfg, font, sources["ttc"])
    rebuild_cmap(font)
    added = apply_variants(cfg, font)
    s2t = apply_s2t(font)
    font.save(out, reorderTables=False)
    print(
        f"[source] 實體化 wght={weight}，補入漢字字形 {merged} 個、韓文諺文字形 {merged_kr} 個，"
        f"簡體碼位 {s2t} 組，傳承字形對照 {added} 組 → {out}"
    )
    return out
