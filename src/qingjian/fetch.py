"""下載與快取 Noto Serif TC（OFL 1.1）。"""
from __future__ import annotations

import hashlib
from pathlib import Path
from urllib.request import urlretrieve

from .config import PipelineConfig

# 固定版次以保證重現性（下載後比對 SHA-256）
NOTO_GF_VF = {
    "url": "https://raw.githubusercontent.com/google/fonts/main/ofl/notoseriftc/NotoSerifTC%5Bwght%5D.ttf",
    "sha256": "0077e18f57c6908f4a000969880940bdb0dad057c0e8d98b49dc364c3d1b09c6",
}
# 補 U+7232（爲）與其他可能缺字：全字集 Noto Serif CJK TC（OFL）
NOTO_CJK_TC_TTC = {
    "url": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Serif/OTC/NotoSerifCJK-Regular.ttc",
    "sha256": "5d9c31a059600193c9d7968a998bde886ccdc77e934006ad243b41794c496a7d",
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, dest: Path, expected: str, force: bool = False) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not force and dest.exists():
        try:
            if _sha256(dest) == expected:
                return dest
        except OSError:
            pass
    urlretrieve(url, dest)  # type: ignore[attr-defined]
    actual = _sha256(dest)
    if actual != expected:
        raise RuntimeError(f"SHA-256 mismatch for {dest}: expected {expected}, got {actual}")
    return dest


def ensure_sources(cfg: PipelineConfig, force: bool = False) -> dict[str, Path]:
    cache = cfg.root / "cache"
    vf = fetch(NOTO_GF_VF["url"], cache / "NotoSerifTC-VF.ttf", NOTO_GF_VF["sha256"], force)
    ttc = fetch(NOTO_CJK_TC_TTC["url"], cache / "NotoSerifCJK-Regular.ttc", NOTO_CJK_TC_TTC["sha256"], force)
    return {"vf": vf, "ttc": ttc}
