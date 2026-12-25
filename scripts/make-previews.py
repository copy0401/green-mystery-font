#!/usr/bin/env python3
"""產生字型預覽圖：CJK / 拉丁大小寫 / 特殊符號 / Nerd 圖示 → docs/images/"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # repo 根目錄
OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)
MAIN = str(ROOT / "dist/GreenMysteryMonoTC-Regular.ttf")
NERD = str(ROOT / "dist/GreenMysteryMonoTCNerdFont-Regular.ttf")


def render(lines, font_path, size, out_name, width=1100, pad_x=16, line_gap=10, top_pad=14):
    font = ImageFont.truetype(font_path, size)
    line_h = size + line_gap
    h = top_pad * 2 + line_h * len(lines)
    img = Image.new("RGB", (width, h), "white")
    d = ImageDraw.Draw(img)
    for i, t in enumerate(lines):
        d.text((pad_x, top_pad + i * line_h), t, font=font, fill="black")
    img.save(OUT / out_name)
    print(f"→ {OUT / out_name} ({img.size[0]}x{img.size[1]})")


# CJK：繁體常用、傳承字形、簡體、日文、韓文
render([
    "繁體：青玄明體 國學明體臺灣 書畫永測試 靑旣爲",
    "簡體：简体中文 国学费发明体汉语 龙马风龟齿门",
    "日文：日本語 こんにちは カタカナ ー・ヴ ﾊﾝｶｸ",
    "韓文：한국어 안녕하세요 한글 테스트 가나다라",
    "標點：「」『』（）…—、。，；：！？～",
], MAIN, 26, "preview-cjk.png", width=1050)

# 拉丁大小寫 + 數字
render([
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "abcdefghijklmnopqrstuvwxyz",
    "0123456789 !?&@#$%()[]{}",
], MAIN, 26, "preview-latin.png", width=1050)

# 特殊符號
render([
    "半形  ,.?!;:()[]{}<>/\\|@#$%^&*_+-=~",
    "全形  ，。？！；：（）【】《》「」『』",
    "符號  ©®™℃℉§¶†‡•·…—–×÷±≠≈≤≥←→↑↓",
], MAIN, 26, "preview-symbols.png", width=1050)

# Nerd 圖示（Powerline / Devicons / Font Awesome / Material / Octicons / 自訂）
render([
    "\ue0b0\ue0b2 \ue700 \uf000 \uf400 \ue62b \uf121",
    "\U000f0001\U000f0002 \uf5f0 \uf290 \uf42e \uf4af \ue7a4",
], NERD, 26, "preview-nerd.png", width=1050)
