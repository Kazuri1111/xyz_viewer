# app.py
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# ==========
# 設定
# ==========
XYZ_ROOT = Path(os.environ.get("XYZ_ROOT", str(Path.home() / "xyz"))).resolve()
ALLOWED_EXT = {".xyz"}

app = FastAPI(title="XYZ Viewer (FastAPI + 3Dmol)")

# 静的ファイル
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def root():
    return FileResponse("static/index_distance.html")

@app.get('/favicon.ico', include_in_schema=False)
async def favicon():
    return FileResponse('favicon.ico')

def _safe_path(rel: str) -> Path:
    """
    XYZ_ROOT 配下のみを許可する安全なパス解決。
    rel は "subdir/file.xyz" のような相対パスのみ想定。
    """
    # 空や絶対パスは拒否
    if not rel or rel.startswith("/") or rel.startswith("~"):
        raise HTTPException(status_code=400, detail="Invalid path.")
    # 正規化して解決
    p = (XYZ_ROOT / rel).resolve()
    if not str(p).startswith(str(XYZ_ROOT)):
        raise HTTPException(status_code=403, detail="Path is outside XYZ_ROOT.")
    return p


def _parse_xyz_multiframe(text: str) -> Dict[str, Any]:
    """
    xyz をフレーム配列に分割して返す。
    1フレーム:
      line1: N
      line2: comment
      next N lines: element x y z
    """
    lines = [ln.rstrip("\n") for ln in text.splitlines()]
    i = 0
    frames: List[Dict[str, Any]] = []

    energy_patterns = [
        re.compile(r"(?i)\benergy\b\s*[:=]\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)"),
        re.compile(r"(?i)\bscf\s+done\b\s*[:=]?\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)"),
        re.compile(r"([+-]?\d+(?:\.\d+)?)$")
    ]

    while i < len(lines):
        # 空行スキップ
        while i < len(lines) and lines[i].strip() == "":
            i += 1
        if i >= len(lines):
            break

        # N
        try:
            n = int(lines[i].strip())
        except ValueError:
            raise ValueError(f"Invalid XYZ format at line {i+1}: atom count not found.")
        i += 1
        if i >= len(lines):
            raise ValueError("Invalid XYZ format: missing comment line.")

        comment = lines[i]
        i += 1

        if i + n > len(lines):
            raise ValueError("Invalid XYZ format: insufficient coordinate lines.")

        block = [str(n), comment] + lines[i : i + n]
        xyz_block = "\n".join(block) + "\n"
        i += n

        # コメントからエネルギー抽出（できる場合のみ）
        energy = None
        for pattern in energy_patterns:
            m = pattern.search(comment)
            if m:
                energy = float(m.group(1))
                break

        frames.append(
            {
                "xyz": xyz_block,
                "comment": comment,
                "energy": energy,
                "natoms": n,
            }
        )

    return {
        "nframes": len(frames),
        "frames": frames,
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "xyz_root": str(XYZ_ROOT)}


@app.get("/api/list")
def list_xyz(path: str = Query("", description="XYZ_ROOT からの相対ディレクトリ")):
    """
    指定ディレクトリ内のサブディレクトリ/xyz を返す
    """
    # path="" は XYZ_ROOT 自体
    rel = path.strip()
    dir_path = XYZ_ROOT if rel == "" else _safe_path(rel)

    if not dir_path.exists() or not dir_path.is_dir():
        raise HTTPException(status_code=404, detail="Directory not found.")

    dirs = []
    files = []

    for p in sorted(dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
        # ルート外へのリンクや、走査中に削除された項目は一覧に含めない。
        try:
            p.resolve().relative_to(XYZ_ROOT)
            mtime = p.stat().st_mtime
        except (OSError, ValueError, RuntimeError):
            continue
        if p.is_dir():
            dirs.append({"name": p.name, "path": str(p.relative_to(XYZ_ROOT)),
                         "mtime": _latest_mtime(p, mtime)})
        else:
            if p.suffix.lower() in ALLOWED_EXT:
                files.append({"name": p.name, "path": str(p.relative_to(XYZ_ROOT)),
                              "mtime": mtime})

    return {"root": str(XYZ_ROOT), "path": rel, "dirs": dirs, "files": files}


def _latest_mtime(directory: Path, latest: float) -> float:
    """配下の全ファイル・ディレクトリの mtime の最大値（秒）を返す。

    シンボリックリンクは追跡せず、循環やルート外への走査を避ける。
    読み取れない項目・走査中に削除された項目はスキップする。
    キャッシュせず、一覧取得のたびにファイル内容の更新も確認する。
    """
    pending = [directory]
    while pending:
        current = pending.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink():
                            continue
                        latest = max(latest, entry.stat(follow_symlinks=False).st_mtime)
                        if entry.is_dir(follow_symlinks=False):
                            pending.append(Path(entry.path))
                    except OSError:
                        continue
        except OSError:
            continue
    return latest


@app.get("/api/load")
def load_xyz(file: str = Query(..., description="XYZ_ROOT からの相対ファイルパス")):
    """
    xyz を読み込み、マルチフレームとして返す
    """
    p = _safe_path(file)
    if not p.exists() or not p.is_file():
        raise HTTPException(status_code=404, detail="File not found.")
    if p.suffix.lower() not in ALLOWED_EXT:
        raise HTTPException(status_code=400, detail="Unsupported file type.")

    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        parsed = _parse_xyz_multiframe(text)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse XYZ: {e}")

    return JSONResponse(
        {
            "file": str(p.relative_to(XYZ_ROOT)),
            "abs_path": str(p),
            **parsed,
        }
    )
