"""設定載入：pipeline.toml、hinting-12-24.toml、variants.toml。"""
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"


class PipelineConfig:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root
        self.pipeline = tomllib.loads((root / "config" / "pipeline.toml").read_text(encoding="utf-8"))
        self.hinting = tomllib.loads((root / "config" / "hinting-12-24.toml").read_text(encoding="utf-8"))
        self.variants = tomllib.loads((root / "config" / "variants.toml").read_text(encoding="utf-8"))

    @property
    def font(self) -> Dict[str, Any]:
        return self.pipeline["font"]

    @property
    def style(self) -> Dict[str, Any]:
        return self.pipeline["style"]

    @property
    def hinting_strategy(self) -> Dict[str, Any]:
        return self.hinting["hinting"]

    @property
    def seeds(self) -> Dict[str, Any]:
        return self.pipeline["seeds"]

    @property
    def model(self) -> Dict[str, Any]:
        return self.pipeline["model"]

    @property
    def acceptance(self) -> Dict[str, Any]:
        return self.pipeline["acceptance"]

    @property
    def install(self) -> Dict[str, Any]:
        return self.pipeline["install"]

    def variant_map(self) -> Dict[int, int]:
        """codepoint -> codepoint 的傳承字形替換表（16 進位字串 -> int）。"""
        out: Dict[int, int] = {}
        for src, dst in self.variants.get("variants", {}).items():
            out[int(src, 16)] = int(dst, 16)
        return out

    def keep_set(self) -> Dict[int, int]:
        """回傳要保留的碼位對應（cp -> 該 cp 在 cmap 中的 glyph name）。"""
        return {int(cp, 16): int(cp, 16) for cp in self.variants.get("keep", {})}

    def load_manifest(self, path: str = "data/seeds/manifest.jsonl") -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for line in (self.root / path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
        return rows

    @staticmethod
    def family_display(zh: bool = False) -> str:
        return ""

    def text_for(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")


def parse_size_pairs(value: Any) -> List[List[int]]:
    """把 TOML 的 [[12,10],[18,10]] 轉成 ideohint 需要的陣列。"""
    if isinstance(value, list):
        return [list(v) for v in value]
    raise TypeError(f"expected size-pair list, got {type(value)}")
