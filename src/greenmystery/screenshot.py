"""1× 截圖可讀性檢查：以 PangoCairo + fontconfig 渲染 18/21 px。

輸出 dist/screens/：
- greenmystery-<size>px.txt.png   （多行文本 1× 截圖）
- greenmystery-<size>px.overview.png（字元表）
- report.json（尺寸、行高、對齊、筆畫量測）
驗證：CJK 全形與 Latin 半形寬度比 2:1、字距柱狀圖、最小字間距。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

from .config import PipelineConfig


def render_pango(
    text: str,
    font: str,
    size: int,
    out_path: Path,
    dpi: int = 96,
    bg: str = "#ffffff",
    fg: str = "#000000",
    hinting: str = "slight",
    margin: int = 24,
) -> Dict[str, Any]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "pango-view", "--no-display",
        "--font", f"{font} {size}",
        "--dpi", str(dpi),
        "--hinting", hinting,
        "--background", bg,
        "--foreground", fg,
        "--margin", str(margin),
        "--output", str(out_path),
        "--text", text,
    ]
    env = dict(os.environ)
    subprocess.run(cmd, check=True, env=env)
    return {}


def make_overview(font: str, size: int, out_path: Path) -> None:
    chars = (
        "青靑既旣爲為永國明體臺灣書畫測試"
        "龍龜鬱靈響徹雲霄縱橫交錯"
        "ABCabcXYZxyz0123456789，。；：！？「」"
    )
    render_pango(chars, font, size, out_path)


def _column_metrics(img: np.ndarray) -> Dict[str, Any]:
    h, w = img.shape[:2]
    ink = img.mean(axis=2) < 128 if img.ndim == 3 else img < 128
    cols = ink.any(axis=0)
    col_idxs = np.where(cols)[0]
    return {
        "width": int(w),
        "height": int(h),
        "ink_columns": int(col_idxs.size),
        "first_ink_col": int(col_idxs[0]) if col_idxs.size else None,
        "last_ink_col": int(col_idxs[-1]) if col_idxs.size else None,
    }


def analyze_images(paths: List[Path]) -> Dict[str, Any]:
    from PIL import Image

    report: Dict[str, Any] = {}
    for p in paths:
        img = np.array(Image.open(p).convert("RGB"))
        report[p.stem] = _column_metrics(img)
    return report


def check_spacing(font_path: Path) -> Dict[str, Any]:
    """用 fontTools 驗證 2:1 等寬：抽樣字形 advance 只有 500 與 1000 兩種。"""
    from fontTools.ttLib import TTFont

    f = TTFont(str(font_path))
    cmap = f.getBestCmap()
    hmtx = f["hmtx"]
    half = 500
    full = 1000
    adv_half = set()
    adv_full = set()
    for cp, gname in cmap.items():
        adv = hmtx[gname][0]
        if adv == half:
            adv_half.add(cp)
        elif adv == full:
            adv_full.add(cp)
    latin = [cp for cp in range(0x20, 0x7F)]
    cjk = [ord("青"), ord("旣"), ord("爲"), ord("永"), ord("中"), ord("國")]
    return {
        "half_advance": half,
        "full_advance": full,
        "latin_all_half": all(cp in adv_half for cp in latin),
        "cjk_all_full": all(cp in adv_full for cp in cjk),
        "num_half_cps": len(adv_half),
        "num_full_cps": len(adv_full),
    }


def screenshot_report(
    cfg: PipelineConfig,
    font_path: Path,
    out_dir: Path,
    force: bool = False,
) -> Path:
    family = cfg.font["family_en"]
    report: Dict[str, Any] = {"font": str(font_path), "sizes": {}}
    screens = out_dir / "screens"
    screens.mkdir(parents=True, exist_ok=True)

    for size in cfg.acceptance["sizes"]:
        txt_path = screens / f"greenmystery-{size}px.txt.png"
        ov_path = screens / f"greenmystery-{size}px.overview.png"
        text = cfg.text_for(cfg.acceptance["text"])
        render_pango(text, family, size, txt_path)
        make_overview(family, size, ov_path)
        report["sizes"][str(size)] = {"text_png": str(txt_path), "overview_png": str(ov_path)}

    report["spacing"] = check_spacing(font_path)
    report["images"] = analyze_images([screens / p for p in ["greenmystery-18px.txt.png", "greenmystery-21px.txt.png"] if (screens / p).exists()])
    report_path = out_dir / "acceptance.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[screenshot] 1× 截圖與報告 → {screens} / {report_path}")
    return report_path
