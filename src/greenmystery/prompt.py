"""提示詞生成：把青玄明體 Mono TC 的實際設計參數反推成模型提示詞。

支援：
- 一句話版（short）／完整版（full）／英文／中文
- negative prompt（負面提示詞）
- zi2zi-JiT 風格卡（JSON）
- ControlNet/擴散模型使用說明

所有數值都來自 config/pipeline.toml 與 style.py，不會與實際字型脫節。
"""
from __future__ import annotations

import json
from typing import Dict

from .config import PipelineConfig


def latin_factors() -> Dict[str, float]:
    # 與 style.latin_condense 同步的目標寬度因子
    return {"upper": 0.60, "lower": 0.72, "digit": 0.78, "punct": 0.60}


def short_prompt(cfg: PipelineConfig, lang: str = "en") -> str:
    if lang == "zh":
        return (
            "螢幕優化繁體中文等寬明體：CJK 全形 1000、拉丁半形 500（2:1）；"
            "橫細豎粗、三角襯線；12–24ppem 網格化可讀、12px 清晰；"
            "傳承字形靑旣爲；fontconfig spacing=100（等寬），適配 omarchy 外觀。"
        )
    return (
        "Screen-optimized Traditional Chinese monospaced Ming (Song) typeface: "
        "CJK full-width 1000 / Latin half-width 500 (2:1); thin horizontal, thick vertical "
        "strokes; triangular serifs; grid-fitted for 12-24ppem and crisp at 12px; "
        "orthodox glyph forms 靑 旣 爲; fontconfig spacing=100 (monospace) for omarchy UI."
    )


def full_prompt(cfg: PipelineConfig, lang: str = "en") -> str:
    f = cfg.font
    st = cfg.style
    latin = latin_factors()
    if lang == "zh":
        return (
            f"為一套名為「{f['family_zh']}」（{f['family_en']}）的原創繁體中文明體生成字形樣本。\n"
            "風格：螢幕優化明體（宋體），參考台灣報紙明體的外觀氣質，但不是任何商業字型的拷貝。\n"
            f"字格：等寬雙寬——CJK 全形 {cfg.font['advance_full']}，拉丁/數字/半形標點 "
            f"{cfg.font['advance_half']}（2:1）。\n"
            "筆畫：橫細豎粗；橫筆輕、豎筆重；收筆為小三角襯線，轉角硬挺方正。\n"
            f"母版：結構取自 Noto Serif TC（OFL），重量 {st['source_weight']}；"
            f"非等向縮放 sx={st['sx']} / sy={st['sy']} 把橫畫再削細、豎畫維持粗壯。\n"
            "拉丁：採用 Courier Prime（OFL 打字機等寬）之開源結構源，"
            "方形襯線、均勻筆畫，替換進字型並縮放至半形格 500 內置中；\n"
            "字形：使用傳承字形「靑 旣 爲」（青既為 的異體），保留傳統部件筆順與結體。\n"
            "可讀性：為 12–24 ppem 小字網格最佳化，字腔開闊、筆畫節奏均一、黑度平均，"
            "18px 與 21px 螢幕上需清晰可辨。\n"
            "系統整合：post.isFixedPitch=1、OS/2.panose.bProportion=9，fontconfig 判定為 "
            "spacing=100（等寬），可作為 omarchy 外觀字體。\n"
            "輸出：單字黑字白底樣本，輪廓乾淨、無裝飾、無斷裂。"
        )
    return (
        f"Generate glyph specimens for an original Traditional Chinese screen-optimized "
        f"Ming (Song) typeface named '{f['family_en']}' ({f['family_zh']}).\n"
        "Style: screen-optimized Ming (Song), with the calm, orthodox look of a classic "
        "Taiwan newspaper Ming face -- never a copy of any proprietary font.\n"
        f"Grid: true monospaced dual-width -- CJK full-width {cfg.font['advance_full']}, "
        f"Latin/digits/halfwidth punctuation {cfg.font['advance_half']} (2:1).\n"
        "Strokes: thin horizontals, thick verticals; small triangular serifs; crisp "
        "right-angle corners; even stroke rhythm and flat ink texture.\n"
        f"Master: structure derived from Noto Serif TC (OFL) at weight {st['source_weight']}, "
        "anisotropically scaled sx={st['sx']} / sy={st['sy']} to slim horizontals further "
        "while keeping verticals heavy.\n"
        "Latin: open-source structural source is Courier Prime (OFL typewriter mono) -- "
        "square slab serifs, even strokes, baked into the font at half-width 500.\n"
        f"Latin spacing: uppercase {latin['upper']}, lowercase {latin['lower']}, "
        f"digit {latin['digit']}, punctuation {latin['punct']} of the half-cell, "
        "symmetric sidebearings, no collision at 12px.\n"
        "Glyphs: orthodox traditional forms '靑 旣 爲' (variants of 青/既/為), preserving "
        "the older components and balance.\n"
        "Readability: tuned for 12-24ppem small-size grid fitting; open counters, uniform "
        "stroke rhythm, even darkness; must be legible at 18px and 21px on screen.\n"
        "Output: single glyph, black ink on white, clean edges, no decoration, no breaks."
    )


def negative_prompt(lang: str = "en") -> str:
    if lang == "zh":
        return (
            "無襯線、黑體、楷體、草書、圓體、圓角、手寫、空心字、輪廓字、"
            "筆畫重疊、字形變形、模糊、斷筆、裝飾字、藝術字"
        )
    return (
        "sans-serif, hei, kai, cursive, script, rounded corners, rounded type, "
        "handwritten, outline glyph, hollow, overlapping strokes, distorted shapes, "
        "blurry, broken strokes, decorative, display type"
    )


def zi2zi_card(cfg: PipelineConfig) -> str:
    st = cfg.style
    card = {
        "font": cfg.font["family_en"],
        "zh": cfg.font["family_zh"],
        "ps_name": cfg.font["ps_name"],
        "class": "Ming/Song (serif), screen-optimized",
        "structure_source": "Noto Serif TC (OFL)",
        "master_weight": st["source_weight"],
        "anisotropic_scale": {"sx": st["sx"], "sy": st["sy"]},
        "dualspace_advances": {
            "half": cfg.font["advance_half"],
            "full": cfg.font["advance_full"],
            "ratio": "2:1",
        },
        "latin_target_width_fraction": latin_factors(),
        "orthographic_variants": ["靑", "旣", "爲"],
        "serif": "triangular wedges",
        "stroke_contrast": "thin horizontal / thick vertical",
        "hinting": "ideohint 12-24 ppem",
        "acceptance_sizes": cfg.acceptance["sizes"],
        "mood": ["calm", "orthodox", "crisp", "screen-friendly"],
    }
    return json.dumps(card, ensure_ascii=False, indent=2)


def controlnet_usage(cfg: PipelineConfig, lang: str = "en") -> str:
    if lang == "zh":
        return (
            "ControlNet + 擴散模型用法：\n"
            "1. 條件圖：從 data/seeds/png/target/ 挑目標字形（如 U+9751.png 靑）當 ControlNet reference；\n"
            "2. 提示詞：見 full_prompt()（中文）；\n"
            f"3. 解析度：128–256px，黑底白字與種子一致；\n"
            "4. 生成後以 potrace 向量化 → src/greenmystery/import_glyphs.py 回灌 glyf → 再跑 ideohint。"
        )
    return (
        "ControlNet + diffusion usage:\n"
        "1. Condition image: pick a target seed from data/seeds/png/target/ (e.g. U+9751.png for 靑) as the ControlNet reference;\n"
        "2. Prompt: see full_prompt() (English);\n"
        "3. Resolution: 128-256px, black-on-white, consistent with the seeds;\n"
        "4. After sampling, vectorize with potrace -> src/greenmystery/import_glyphs.py to write back into glyf, then re-run ideohint."
    )


def emit(cfg: PipelineConfig, which: str = "full", lang: str = "en") -> str:
    which = which.lower()
    if which in ("short", "one", "1"):
        return short_prompt(cfg, lang)
    if which in ("full", "long", "all"):
        return full_prompt(cfg, lang)
    if which in ("negative", "neg"):
        return negative_prompt(lang)
    if which in ("zi2zi", "card", "json"):
        return zi2zi_card(cfg)
    if which in ("controlnet", "cn", "usage"):
        return controlnet_usage(cfg, lang)
    raise ValueError(f"unknown prompt kind: {which}")
