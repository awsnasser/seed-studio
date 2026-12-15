"""Seed Studio's isolated, single-job Apple Silicon image worker.
Only setup contacts the network. Render receives a private job directory.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
import venv
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # -I excludes even the script directory.
from ideogram46 import pins

FILES = tuple(f for f in pins.PINNED_FILES_MLX4
              if f["path"].startswith("image-model/") or f["path"] in ("NOTICE", "LICENSE-IDEOGRAM-4-6-NON-COMMERCIAL"))
TOTAL = sum(f["bytes"] for f in FILES)
REV = pins.COMMUNITY_MLX4_REVISION
CHUNK = 4 * 1024 * 1024


def update(message, fraction=None):
    print(json.dumps({"message": message, "fraction": fraction}), flush=True)


def valid(path, spec):
    if not path.is_file() or path.stat().st_size != spec["bytes"]:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == spec["sha256"]


def download(root, spec, done, context, opener=urllib.request.urlopen):
    name, size = spec["path"], spec["bytes"]
    target = root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    update(f"Checking {name}", done / TOTAL)
    if valid(target, spec):
        return
    partial = target.with_suffix(target.suffix + ".part")
    for attempt in range(4):
        pos = partial.stat().st_size if partial.is_file() else 0
        if pos == size and valid(partial, spec):
            break
        if pos >= size:
            pos = 0
        url = pins.file_url("mlx4", name)
        req = urllib.request.Request(url, headers={"User-Agent": "Seed-Studio/0.3"})
        if pos:
            req.add_header("Range", f"bytes={pos}-")
        try:
            with opener(req, timeout=90, context=context) as res:
                if res.status == 200:
                    pos = 0
                elif res.status != 206 or not res.headers.get("Content-Range", "").startswith(f"bytes {pos}-"):
                    raise RuntimeError("The model server returned an invalid byte range. Retry setup.")
                with partial.open("ab" if pos else "wb") as out:
                    while chunk := res.read(CHUNK):
                        pos += len(chunk)
                        if pos > size:
                            raise RuntimeError("Unexpected model file size. Retry setup.")
                        out.write(chunk)
                        if pos == size or pos % (8 * CHUNK) < CHUNK:
                            update(f"Downloading {(done+pos)/1e9:.2f} of {TOTAL/1e9:.2f} GB", (done+pos)/TOTAL)
            if valid(partial, spec):
                break
            if pos == size:
                raise RuntimeError(f"SHA-256 mismatch for {name}. Retry to replace the damaged file.")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt == 3:
                raise RuntimeError(f"Could not download {name} from Hugging Face. Check the connection and resume.") from exc
        time.sleep(2 ** attempt)
    else:
        raise RuntimeError(f"Incomplete download of {name}. Resume in Settings.")
    partial.replace(target)


def bootstrap(root):
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise RuntimeError("Use an Apple Silicon Mac and an arm64 build of Python.")
    if sys.version_info[:2] not in ((3, 11), (3, 12), (3, 13)):
        raise RuntimeError("Install Python 3.12 for Apple Silicon, then retry.")
    update("Preparing a private Python environment")
    env = root / "venv"
    venv.EnvBuilder(with_pip=True, symlinks=True).create(env)
    python = str(env / "bin" / "python3")
    update("Installing MLX and image libraries from PyPI")
    result = subprocess.run([python, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check",
                             "install", "--only-binary=:all:", "--index-url", "https://pypi.org/simple",
                             "-r", str(HERE / "requirements.txt")], stdout=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError("Could not install MLX packages. Check access to PyPI and use Python 3.12 on macOS 15 or later.")
    os.execv(python, [python, "-I", "-B", "-u", str(__file__), "fetch", str(root)])


def verify_runtime():
    import mlx.core as mx
    import numpy
    from PIL import Image
    from tokenizers import Tokenizer
    from ideogram46.models import Ideogram46Engine
    if not mx.metal.is_available():
        raise RuntimeError("Metal is unavailable. Use an Apple Silicon Mac.")
    mx.eval(mx.array([1, 2]) + 1)


def fetch(root):
    import certifi
    from tokenizers import Tokenizer
    update("Checking Metal and MLX")
    verify_runtime()
    ctx = ssl.create_default_context(cafile=certifi.where())
    model = root / "model"
    required = sum(f["bytes"] for f in FILES if not (model / f["path"]).is_file())
    partial = sum(min(f["bytes"], p.stat().st_size) for f in FILES
                  if (p := model / (f["path"] + ".part")).is_file())
    if shutil.disk_usage(root).free < required - partial + 1_000_000_000:
        raise RuntimeError("Free at least 11 GB on this Mac and resume setup.")
    done = 0
    for f in FILES:
        download(model, f, done, ctx)
        done += f["bytes"]
    Tokenizer.from_file(str(model / "image-model/tokenizer/tokenizer.json"))
    marker = root / "verified.tmp"
    marker.write_text(json.dumps({"revision": REV, "files": {f["path"]: f["bytes"] for f in FILES}}))
    marker.replace(root / "verified.json")
    update("Ideogram is ready", 1.0)


def render(root, job):
    update("Loading Ideogram on this Mac")
    import mlx.core as mx
    from PIL import Image, ImageOps
    from ideogram46.models import Ideogram46Engine, _ChunkedConv2d

    spec = json.loads((job / "request.json").read_text(encoding="utf-8"))
    opts = spec["settings"]
    count = spec["references"]
    if not 0 <= count <= 4:
        raise ValueError("Ideogram accepts up to four reference images.")
    refs = []
    for i in range(count):
        with Image.open(job / f"ref-{i}") as im:
            refs.append(ImageOps.exif_transpose(im).convert("RGB"))
    steps = {"draft": 8, "standard": 12}[opts.get("steps", "standard")]
    tier = {"1 MP": "standard", "2 MP": "high"}[opts.get("size", "1 MP")]
    aspect = opts.get("aspect", "auto")
    if aspect == "auto" and refs:
        aspect = f"{refs[0].width}:{refs[0].height}"
    w, h = pins.resolve_canvas(tier, aspect)
    mx.set_cache_limit(256 * 1024**2)
    _ChunkedConv2d.GLOBAL_ENABLED = True
    engine = Ideogram46Engine(root / "model", low_memory="llm", prompt_cache=False, ref_cache=False)
    try:
        latents, grids = None, []
        if refs:
            update("Encoding references")
            latents, grids = engine.encode_references(refs, target_canvas=(w, h))
        update("Encoding prompt")
        features, length = engine.encode_prompt(spec["prompt"], has_references=bool(refs),
                                                original_prompt=spec["prompt"], canvas_size=(w, h))
        def progress(i, total, seconds):
            update(f"Generating · {i}/{total}", i / total)
        noise = engine.denoise_batch(features, length, latents, grids, w, h, steps,
                                     [spec["seed"]], on_step=progress)
        update("Decoding PNG")
        image = engine.decode(noise[0], w, h, first_reference=refs[0] if refs else None)
        image.save(job / "output.png", format="PNG")
    finally:
        engine.close()


def main():
    os.umask(0o077)
    mode, root = sys.argv[1], Path(sys.argv[2])
    if mode == "setup":
        bootstrap(root)
    elif mode == "fetch":
        fetch(root)
    elif mode == "render":
        render(root, Path(sys.argv[3]))
    else:
        raise ValueError("Unknown worker mode")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"error": str(exc)[:360] or type(exc).__name__}), flush=True)
        sys.exit(1)
