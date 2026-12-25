"""建置與命名：把 styled（未命名）字型變成青玄明體 Mono TC。

流程：subset（big5-l1 / big5-l1l2 / full）→ 命名 → dist/*.ttf
再以 fontforge 轉出 OTF（CFF）。OTF 未含 ideohint 指令，由 FreeType autohinter 處理。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Collection, List, Optional

from fontTools.ttLib import TTFont
from fontTools.subset import Options, Subsetter

from .config import PipelineConfig

FONT_WEIGHT = 400


# 日文（平假名/片假名/濁點/長音/半形片假名）、韓文（諺文音節/Jamo/相容 Jamo/半形）、
# 全形表單；讓預設子集在日、韓文輸入時不缺字。
EXTRA_RANGES = [
    (0x3040, 0x30FF),  # Hiragana + Katakana（含 ー、・、゛、゜、ヽ、ヾ、ヴ、ヵ、ヶ）
    (0x31F0, 0x31FF),  # Katakana Phonetic Extensions
    (0xFF01, 0xFF5E),  # Fullwidth forms（！～ 等）
    (0xFF61, 0xFF9F),  # Halfwidth katakana + punctuation（｡｢｣､･ｦ…ﾟ）
    (0x1100, 0x11FF),  # Hangul Jamo
    (0x3130, 0x318F),  # Hangul Compatibility Jamo
    (0xA960, 0xA97F),  # Hangul Jamo Extended-A
    (0xAC00, 0xD7A3),  # Hangul Syllables（11,172 音節）
    (0xD7B0, 0xD7FF),  # Hangul Jamo Extended-B
    (0xFFA0, 0xFFDC),  # Halfwidth Hangul
]


def _charset_big5_l1(cfg: PipelineConfig) -> List[str]:
    """Big5 全字集 + GBK 漢字 + 日文假名 + 韓文諺文 + 拉丁/標點 + 種子字。"""
    chars = set()
    for hi in range(0xA1, 0xFA):
        for lo in list(range(0x40, 0x7F)) + list(range(0xA1, 0xFF)):
            try:
                ch = bytes([hi, lo]).decode("big5")
            except UnicodeDecodeError:
                continue
            if ch.isprintable():
                chars.add(ch)
    # GBK 漢字全收（含 GB2312 Level 1/2 與 GBK 擴充簡體，如 喆/镕/啰），
    # 讓簡體碼位在預設 big5-l1 子集內完整可用
    for cp in range(0x4E00, 0xA000):
        ch = chr(cp)
        try:
            ch.encode("gbk")
        except UnicodeEncodeError:
            continue
        if ch.isprintable():
            chars.add(ch)
    # 半形 / 全形拉丁與標點
    for cp in list(range(0x20, 0x7F)) + list(range(0xA0, 0x300)) + list(range(0x3000, 0x3040)):
        try:
            chars.add(chr(cp))
        except ValueError:
            continue
    # 日文、韓文、全形表單
    for lo, hi in EXTRA_RANGES:
        chars.update(chr(cp) for cp in range(lo, hi + 1))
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


def strip_ligatures(font: TTFont, keep: Collection[str] = ("ccmp",)) -> None:
    """移除 OpenType GSUB 連字規則，確保等寬對齊不被 2→1 格連字破壞。

    等寬字型若保留 `liga`（f+i→ﬁ、f+l→ﬂ 等），塑形器（HarfBuzz）會把
    兩個半形字元併成一個半形格，導致游標位置與顯示錯位。此函式：

    - 刪除 `liga` / `dlig` feature 及其引用的 type-4 ligature lookup；
    - 保留 `ccmp`（CJK 單位/假名濁點合成，全形 1000，不影響對齊）；
    - `aalt`（access all alternates）引用的是 type-1/3 lookup，與連字無關，不受影響。

    刪除後 FeatureList/LookupList 的索引會前移，因此同時對所有 feature 的
    LookupListIndex、所有 langsys 的 FeatureIndex 做重映射；FeatureVariations
    若引用被刪的 feature 則整筆移除。
    """
    gsub = font["GSUB"].table
    if gsub.FeatureList is None or gsub.LookupList is None:
        return

    lig_tags = {"liga", "dlig"}
    drop_feat: set = set()
    drop_lookup: set = set()
    for i, fr in enumerate(gsub.FeatureList.FeatureRecord):
        if fr.FeatureTag in lig_tags and fr.FeatureTag not in keep:
            drop_feat.add(i)
            drop_lookup.update(fr.Feature.LookupListIndex)

    if not drop_feat:
        return

    # 只刪除「只被被刪 feature 引用」的 lookup；ccmp 等保留 feature 共用的 lookup 不動。
    used_by: dict[int, set] = {i: set() for i in range(len(gsub.LookupList.Lookup))}
    for i, fr in enumerate(gsub.FeatureList.FeatureRecord):
        for li in fr.Feature.LookupListIndex:
            used_by.setdefault(li, set()).add(i)
    removable_lookups = {
        li for li in drop_lookup
        if used_by.get(li, set()).issubset(drop_feat)
    }

    # 舊索引 → 新索引 的映射（保持剩餘項目相對順序）
    feat_map: dict[int, int] = {}
    keep_recs = []
    for i, fr in enumerate(gsub.FeatureList.FeatureRecord):
        if i not in drop_feat:
            feat_map[i] = len(keep_recs)
            keep_recs.append(fr)
    lookup_map: dict[int, int] = {}
    keep_lookups = []
    for i, lu in enumerate(gsub.LookupList.Lookup):
        if i not in removable_lookups:
            lookup_map[i] = len(keep_lookups)
            keep_lookups.append(lu)

    # 1) 重映射每個保留 feature 的 LookupListIndex
    for fr in keep_recs:
        fr.Feature.LookupListIndex = [
            lookup_map[li] for li in fr.Feature.LookupListIndex if li in lookup_map
        ]

    gsub.FeatureList.FeatureRecord = keep_recs
    gsub.LookupList.Lookup = keep_lookups

    # 2) 重映射各 langsys 的 FeatureIndex / ReqFeatureIndex
    if gsub.ScriptList is not None:
        for sr in gsub.ScriptList.ScriptRecord:
            langs: list = []
            if sr.Script.DefaultLangSys is not None:
                langs.append(sr.Script.DefaultLangSys)
            langs.extend(ls.LangSys for ls in (sr.Script.LangSysRecord or []))
            for ls in langs:
                ls.FeatureIndex = [feat_map[i] for i in ls.FeatureIndex if i in feat_map]
                if ls.ReqFeatureIndex != 0xFFFF:
                    if ls.ReqFeatureIndex in feat_map:
                        ls.ReqFeatureIndex = feat_map[ls.ReqFeatureIndex]
                    else:
                        ls.ReqFeatureIndex = 0xFFFF

    # 3) FeatureVariations：引用被刪 feature 的變體整筆移除
    fvs = getattr(gsub, "FeatureVariations", None)
    if fvs is not None:
        kept = []
        for rec in fvs.FeatureVariationRecord:
            subs = []
            ok = True
            for feat_idx, lookup_idx in rec.FeatureTableSubstitution.Substitution:
                if feat_idx not in feat_map:
                    ok = False
                    break
                if lookup_idx in lookup_map:
                    subs.append((feat_map[feat_idx], lookup_map[lookup_idx]))
                else:
                    ok = False
                    break
            if ok:
                rec.FeatureTableSubstitution.Substitution = subs
                kept.append(rec)
        if kept:
            fvs.FeatureVariationRecord = kept
        else:
            gsub.FeatureVariations = None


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
        strip_ligatures(font)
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
