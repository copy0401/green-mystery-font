"""ideohint 包裝：otfcc + ideohint 安裝與執行。

流程：styled.ttf → otfccdump → otd2hgl（漢字）→ hint 12–24ppem
→ instruct → apply → otfccbuild → hinted.ttf
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

from .config import PipelineConfig

TOOLS = "cache/tools"


def _which(cfg: PipelineConfig, name: str) -> Path:
    p = cfg.root / TOOLS / name
    return p


def ensure_otfcc(cfg: PipelineConfig, force: bool = False) -> Path:
    """建置 otfcc（如未存在）。回傳 bin 目錄。"""
    bin_dir = cfg.root / TOOLS / "otfcc" / "bin"
    if bin_dir.exists() and (bin_dir / "otfccdump").exists() and not force:
        return bin_dir
    src = cfg.root / TOOLS / "src"
    otfcc_src = src / "otfcc-0.10.4"
    premake = src / "premake" / "premake5"
    subprocess.run(["chmod", "+x", str(premake)], check=True)
    subprocess.run([str(premake), "gmake"], cwd=otfcc_src, check=True)
    subprocess.run(
        ["make", "config=release_x64", "-j", str(4)],
        cwd=otfcc_src / "build" / "gmake",
        check=True,
    )
    # 搬進 cache/tools/otfcc/bin
    shutil.rmtree(bin_dir.parent, ignore_errors=True)
    shutil.copytree(otfcc_src / "bin" / "release-x64", bin_dir)
    return bin_dir


def ensure_ideohint(cfg: PipelineConfig, force: bool = False) -> Path:
    """以 npm 安裝 ideohint。回傳 bin/ideohint.js。"""
    ih_dir = cfg.root / TOOLS / "ideohint"
    if ih_dir.exists() and not force:
        return ih_dir / "node_modules" / "ideohint" / "bin" / "ideohint.js"
    ih_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["npm", "init", "-y"], cwd=ih_dir, check=True, capture_output=True)
    subprocess.run(
        ["npm", "install", "--no-audit", "--no-fund", "ideohint@1.17.4"],
        cwd=ih_dir,
        check=True,
    )
    return ih_dir / "node_modules" / "ideohint" / "bin" / "ideohint.js"


def _node(args: List[str], cwd: Optional[Path] = None) -> None:
    subprocess.run(["node", *args], cwd=cwd, check=True)


def run_ideohint(
    cfg: PipelineConfig,
    styled_ttf: Path,
    out_ttf: Path,
    params: Optional[Path] = None,
    blocks: int = 4,
    force: bool = False,
) -> Path:
    if out_ttf.exists() and not force:
        return out_ttf
    work = cfg.root / "run" / "hint"
    work.mkdir(parents=True, exist_ok=True)
    ih = ensure_ideohint(cfg)
    bin_dir = ensure_otfcc(cfg)
    params = params or cfg.root / cfg.pipeline["hinting"]["params"]

    dump = work / "styled.otd"
    subprocess.run([str(bin_dir / "otfccdump"), str(styled_ttf), "-o", str(dump)], check=True)

    hgl = work / "styled.hgl"
    _node([str(ih), "otd2hgl", str(dump), "-o", str(hgl)])

    # 平行 hint（可設 --blocks 1）
    hgi_parts: List[Path] = []
    procs = []
    for m in range(blocks):
        part = work / f"part{m}.hgi"
        hgi_parts.append(part)
        procs.append(
            subprocess.Popen(
                [
                    "node", str(ih), "hint", str(hgl), "-o", str(part),
                    "-d", str(blocks), "-m", str(m), "-p", str(params),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
        )
    for p in procs:
        p.wait()
        if p.returncode:
            raise RuntimeError("ideohint hint 失敗")

    hgi = work / "merged.hgi"
    _node([str(ih), "merge", *[str(p) for p in hgi_parts], "-o", str(hgi)])

    hgs = work / "styled.hgs"
    _node([str(ih), "instruct", str(hgi), "-o", str(hgs), "-p", str(params)])

    applied = work / "styled.hinted.otd"
    _node([str(ih), "apply", str(hgs), str(dump), "-o", str(applied), "-p", str(params)])

    subprocess.run([str(bin_dir / "otfccbuild"), str(applied), "-o", str(out_ttf)], check=True)
    print(f"[hint] ideohint 12–24ppem → {out_ttf}")
    return out_ttf
