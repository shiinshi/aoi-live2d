#!/usr/bin/env python3
"""
Pack Aoi Live2D part images + src/viewer.html into a single self-contained index.html.

Usage:
  # Rebuild index.html preserving existing high-res embedded assets in index.html:
  python3 build.py

  # Replace/add specific updated parts from parts/ while preserving existing high-res layers:
  python3 build.py --merge-parts backhair eye_l_sclera eye_l_iris eye_l_hl eye_l_lash eye_r_sclera eye_r_iris eye_r_hl eye_r_lash

  # Rebuild index.html 100% from parts/*.webp (or *.png):
  python3 build.py --from-parts [--max-dim 1200] [--quality 90]
"""
import argparse
import base64
import io
import json
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
TEMPLATE_PATH = ROOT / "src" / "viewer.html"
INDEX_PATH = ROOT / "index.html"
PARTS_DIR = ROOT / "parts"

# Deterministic draw order + group metadata (#12 描画順)
LAYER_ORDER = [
    ("backhair", "back"),
    ("trousers", "body"),
    ("sweater", "body"),
    ("cardigan", "body"),
    ("arm_l", "body"),
    ("arm_r", "body"),
    ("face", "head"),
    ("blush", "head"),
    ("eye_l", "head eye"),
    ("eye_r", "head eye"),
    ("eye_l_sclera", "head eye"),
    ("eye_l_iris", "head eye"),
    ("eye_l_hl", "head eye"),
    ("eye_l_lash", "head eye"),
    ("eye_r_sclera", "head eye"),
    ("eye_r_iris", "head eye"),
    ("eye_r_hl", "head eye"),
    ("eye_r_lash", "head eye"),
    ("eyes_closed", "head closed"),
    ("eye_closed_l", "head closed"),
    ("eye_closed_r", "head closed"),
    ("brow_l", "head"),
    ("brow_r", "head"),
    ("nose", "head"),
    ("mouth_closed", "head mouthc"),
    ("mouth_open", "head moutho"),
    ("sidehair_l", "head side"),
    ("sidehair_r", "head side"),
    ("sidehair_right", "head side"),
    ("bangs", "head"),
]
CLS_MAP = dict(LAYER_ORDER)


def extract_existing_layers(html_text: str):
    m = re.search(r"const L\s*=\s*(\[.*?\]);", html_text, re.S)
    if not m:
        raise RuntimeError("Could not find `const L = [...]` in existing index.html")
    return json.loads(m.group(1))


def pack_single_part(name: str, max_dim: int = 1200, quality: int = 92):
    candidate = None
    for ext in (".png", ".webp"):
        p = PARTS_DIR / f"{name}{ext}"
        if p.exists():
            candidate = p
            break
    if not candidate:
        return None

    im = Image.open(candidate).convert("RGBA")
    W, H = im.size
    bbox = im.getbbox()
    if not bbox:
        return None
    pad = 2
    x0 = max(0, bbox[0] - pad)
    y0 = max(0, bbox[1] - pad)
    x1 = min(W, bbox[2] + pad)
    y1 = min(H, bbox[3] + pad)
    crop = im.crop((x0, y0, x1, y1))

    cw, ch = crop.size
    if max(cw, ch) > max_dim:
        scale = max_dim / max(cw, ch)
        crop = crop.resize((max(1, int(cw * scale)), max(1, int(ch * scale))), Image.LANCZOS)

    buf = io.BytesIO()
    # Use lossless WebP for small crisp facial parts (eyes/brows/mouth)
    use_lossless = max(crop.size) <= 260
    if use_lossless:
        crop.save(buf, format="WEBP", lossless=True)
    else:
        crop.save(buf, format="WEBP", quality=quality, method=6)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    print(f"  packed {name:16s} from {candidate.name:20s} -> {crop.size} ({'lossless' if use_lossless else f'q={quality}'})")
    return {
        "name": name,
        "cls": CLS_MAP.get(name, "head"),
        "x": (x0 / W) * 100.0,
        "y": (y0 / H) * 100.0,
        "w": ((x1 - x0) / W) * 100.0,
        "h": ((y1 - y0) / H) * 100.0,
        "src": f"data:image/webp;base64,{b64}",
    }


def pack_from_parts(max_dim: int = 1200, quality: int = 92):
    layers = []
    for name, _ in LAYER_ORDER:
        item = pack_single_part(name, max_dim=max_dim, quality=quality)
        if item:
            layers.append(item)
    return layers


def main():
    parser = argparse.ArgumentParser(description="Build standalone Aoi Live2D index.html")
    parser.add_argument("--from-parts", action="store_true", help="Pack all images fresh from parts/ directory")
    parser.add_argument("--merge-parts", nargs="+", metavar="NAME", help="Merge/update specific parts from parts/ into existing high-res embedded layers")
    parser.add_argument("--max-dim", type=int, default=1200, help="Max pixel dimension per cropped part")
    parser.add_argument("--quality", type=int, default=92, help="WebP quality (0-100) for large parts")
    args = parser.parse_args()

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    if args.from_parts:
        print("Packing all layers from parts/ ...")
        layers = pack_from_parts(max_dim=args.max_dim, quality=args.quality)
    elif args.merge_parts:
        print(f"Merging {len(args.merge_parts)} parts from parts/ into existing high-res layers ...")
        existing = {l["name"]: l for l in extract_existing_layers(INDEX_PATH.read_text(encoding="utf-8"))}
        for name in args.merge_parts:
            item = pack_single_part(name, max_dim=args.max_dim, quality=args.quality)
            if not item:
                raise RuntimeError(f"Part '{name}' not found in {PARTS_DIR}")
            existing[name] = item
        layers = [existing[name] for name, _ in LAYER_ORDER if name in existing]
    else:
        print("Preserving high-res embedded layers from existing index.html ...")
        layers = extract_existing_layers(INDEX_PATH.read_text(encoding="utf-8"))

    layers_json = json.dumps(layers, ensure_ascii=False, separators=(",", ":"))
    out_html = template.replace("__AOI_LAYERS_JSON__", layers_json, 1)
    INDEX_PATH.write_text(out_html, encoding="utf-8")
    print(f"Built {INDEX_PATH} ({len(out_html)/1024:.1f} KB, {len(layers)} layers)")


if __name__ == "__main__":
    main()
