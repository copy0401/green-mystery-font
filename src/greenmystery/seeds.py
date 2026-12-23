"""種子字形：來源（Noto Serif TC）/ 目標（青玄明體）成對渲染。

產出：
- data/seeds/png/source/<U+XXXX>.png   （512×512 白底黑字）
- data/seeds/png/target/<U+XXXX>.png
- data/seeds/manifest.jsonl
- data/seeds/contact-sheet.png
並可寫出 zi2zi-JiT 的 1024×256 [source|target|ref1|ref2] 資料集。
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont

from .config import PipelineConfig
from fontTools.ttLib import TTFont

GRAY = (200, 200, 200)


def _cell(image: Image.Image, font: ImageFont.FreeTypeFont, char: str) -> Image.Image:
    img = Image.new("L", (image.width, image.height), 255)
    draw = ImageDraw.Draw(img)
    draw.text((image.width // 2, image.height // 2), char, font=font, fill=0, anchor="mm")
    return img


def _offsets(cell: Image.Image) -> tuple:
    px = cell.load()
    w, h = cell.size
    xs: List[int] = []
    ys: List[int] = []
    for y in range(h):
        for x in range(w):
            if px[x, y] < 128:
                xs.append(x)
                ys.append(y)
    if not xs:
        return (w // 2, h // 2)
    return ((w - (max(xs) - min(xs) + 1)) // 2 - min(xs), (h - (max(ys) - min(ys) + 1)) // 2 - min(ys))


def render_char(font_path: Path, char: str, resolution: int = 512) -> Image.Image:
    """把單一字形渲染成 resolution×resolution 白底黑字（約 0.9 em 格）。"""
    font = ImageFont.truetype(str(font_path), int(resolution * 0.9))
    img = Image.new("L", (resolution, resolution), 255)
    draw = ImageDraw.Draw(img)
    draw.text((resolution // 2, resolution // 2), char, font=font, fill=0, anchor="mm")
    # 置中
    px = img.load()
    xs: List[int] = []
    ys: List[int] = []
    for y in range(resolution):
        for x in range(resolution):
            if px[x, y] < 128:
                xs.append(x)
                ys.append(y)
    if xs:
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        ox = (resolution - (x1 - x0 + 1)) // 2 - x0
        oy = (resolution - (y1 - y0 + 1)) // 2 - y0
        shifted = Image.new("L", (resolution, resolution), 255)
        shifted.paste(img.crop((x0, y0, x1 + 1, y1 + 1)), (ox, oy))
        img = shifted
    return img


def build_seeds(
    cfg: PipelineConfig,
    source_font: Path,
    target_font: Path,
    force: bool = False,
) -> Path:
    seeds = cfg.root / cfg.seeds["chars"]
    png_dir = cfg.root / cfg.seeds["png_dir"]
    manifest = cfg.root / cfg.seeds["manifest"]
    resolution = int(cfg.seeds["resolution"])

    src_dir = png_dir / "source"
    dst_dir = png_dir / "target"
    src_dir.mkdir(parents=True, exist_ok=True)
    dst_dir.mkdir(parents=True, exist_ok=True)

    if manifest.exists() and not force:
        return manifest

    chars = (seeds.read_text(encoding="utf-8").strip() or "永").replace("\n", "")
    src_cmap = TTFont(str(source_font)).getBestCmap()
    dst_cmap = TTFont(str(target_font)).getBestCmap()

    rows: List[Dict] = []
    for i, ch in enumerate(chars):
        if ord(ch) not in src_cmap or ord(ch) not in dst_cmap:
            continue
        src_img = render_char(source_font, ch, resolution)
        dst_img = render_char(target_font, ch, resolution)
        fname = f"U+{ord(ch):04X}"
        src_img.save(src_dir / f"{fname}.png")
        dst_img.save(dst_dir / f"{fname}.png")
        rows.append(
            {
                "index": i,
                "codepoint": fname,
                "char": ch,
                "source": f"png/source/{fname}.png",
                "target": f"png/target/{fname}.png",
                "style": {"sx": cfg.style["sx"], "sy": cfg.style["sy"]},
            }
        )

    with open(manifest, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    _contact_sheet(rows, src_dir, dst_dir, png_dir)
    print(f"[seeds] 種子字形 {len(rows)} 個 → {manifest}")
    return manifest


def _contact_sheet(rows: List[Dict], src_dir: Path, dst_dir: Path, out_dir: Path) -> None:
    if not rows:
        return
    per_row = 12
    res = 96
    n_rows = (len(rows) + per_row - 1) // per_row
    sheet = Image.new("L", (per_row * res * 2 + 40, n_rows * res + 24), 255)
    d = ImageDraw.Draw(sheet)
    for i, row in enumerate(rows):
        r, c = divmod(i, per_row)
        s = Image.open(src_dir / f"{row['codepoint']}.png").resize((res, res))
        t = Image.open(dst_dir / f"{row['codepoint']}.png").resize((res, res))
        sheet.paste(s, (20 + c * res * 2, 12 + r * res))
        sheet.paste(t, (20 + c * res * 2 + res, 12 + r * res))
    sheet.save(out_dir / "contact-sheet.png")


def build_zi2zi_dataset(
    cfg: PipelineConfig,
    manifest: Path,
    out_dir: Optional[Path] = None,
    num_train: int = 600,
    seed: int = 42,
    force: bool = False,
) -> Path:
    """依 zi2zi-JiT 格式寫出 1024×256 [source|target|ref1|ref2]。"""
    out_dir = out_dir or cfg.root / cfg.model["dataset_dir"]
    train = out_dir / "train" / "001_GreenMystery"
    test = out_dir / "test" / "001_GreenMystery"
    train.mkdir(parents=True, exist_ok=True)
    test.mkdir(parents=True, exist_ok=True)

    rows = [json.loads(l) for l in manifest.read_text(encoding="utf-8").splitlines()]
    base = manifest.parent
    rng = random.Random(seed)
    sel = rng.sample(rows, min(num_train, len(rows)))
    test_rows = [r for r in rows if r not in sel]
    for split, items, d in (("train", sel, train), ("test", test_rows, test)):
        refs = [r["codepoint"] for r in items]
        for j, row in enumerate(items):
            s = Image.open(base / row["source"]).resize((256, 256))
            t = Image.open(base / row["target"]).resize((256, 256))
            grid = Image.new("RGB", (256, 256), (255, 255, 255))
            k = 0
            for ref in refs:
                if k >= 8:
                    break
                if ref == row["codepoint"]:
                    continue
                rf_path = base / next(r2["target"] for r2 in rows if r2["codepoint"] == ref)
                rf = Image.open(rf_path).resize((128, 128))
                grid.paste(rf, (k % 2 * 128, k // 2 * 128))
                k += 1
            combined = Image.new("RGB", (1024, 256), (255, 255, 255))
            combined.paste(s, (0, 0))
            combined.paste(t, (256, 0))
            combined.paste(grid, (512, 0))
            combined.paste(grid, (768, 0))
            combined.save(d / f"{j:05d}_{row['codepoint']}.jpg", quality=95)
    (out_dir / "test" / "test.npz").touch()
    print(f"[seeds] zi2zi-JiT 資料集 → {out_dir}")
    return out_dir
