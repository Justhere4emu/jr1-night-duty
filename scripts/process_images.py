#!/usr/bin/env python3
"""
Convert raw clinical images from C:\\JR1Temp\\raw_images into compressed,
uncropped .webp files in images/, and print ready-to-paste media[] JSON blocks
matching JR1 Night Duty's pack schema (index.html).

Usage:
    python scripts/process_images.py
    python scripts/process_images.py --input C:\\JR1Temp\\raw_images --output images --max-dim 1280 --quality 82

Optional sidecar metadata file (C:\\JR1Temp\\raw_images\\metadata.json):
    {
      "herpes_zoster.jpg": {
        "moduleId": "derm-sjs-ulcers",
        "briefingId": "derm-sjs-b2",
        "alt": "Herpes zoster dermatomal vesicles on erythema",
        "sourceName": "DermNet NZ",
        "license": "CC BY-NC-ND 3.0 NZ",
        "attributionUrl": "https://dermnetnz.org/topics/herpes-zoster",
        "preserveUncropped": true
      }
    }

Notes:
  - Requires Pillow: python -m pip install Pillow
  - Diagnostic and watermarked images (DermNet NZ, X-rays, ECGs, CT/MRI/USG)
    are NEVER cropped and default to "preserveUncropped": true.
  - Do NOT use synthetic/AI-generated clinical scans, ECGs, or skin lesions.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageOps
except ImportError:
    print(
        "ERROR: Pillow is not installed. Install it with:\n"
        "  python -m pip install Pillow",
        file=sys.stderr,
    )
    sys.exit(1)

DEFAULT_INPUT = Path(r"C:\JR1Temp\raw_images")
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = REPO_ROOT / "images"
SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".gif"}
DIAGNOSTIC_KEYWORDS = (
    "dermnet",
    "derm",
    "xray",
    "x-ray",
    "cxr",
    "axr",
    "ecg",
    "ekg",
    "ct",
    "mri",
    "usg",
    "ultrasound",
    "histo",
    "slide",
    "rash",
    "lesion",
    "ulcer",
    "radiograph",
)


def slugify_stem(name: str) -> str:
    """Convert a filename stem into a clean, URL-safe lowercase slug."""
    stem = Path(name).stem.lower()
    stem = re.sub(r"[^a-z0-9]+", "_", stem).strip("_")
    return stem or "image"


def title_from_slug(slug: str) -> str:
    return slug.replace("_", " ").strip().capitalize()


def is_diagnostic_or_watermarked(filename: str, meta: dict[str, Any]) -> bool:
    if isinstance(meta.get("preserveUncropped"), bool):
        return meta["preserveUncropped"]
    haystack = " ".join(
        [
            filename.lower(),
            str(meta.get("sourceName", "")).lower(),
            str(meta.get("alt", "")).lower(),
            str(meta.get("attributionUrl", "")).lower(),
        ]
    )
    if any(kw in haystack for kw in DIAGNOSTIC_KEYWORDS):
        return True
    # Safe clinical default: never crop unless explicitly overridden in metadata.json
    return True


def load_metadata(input_dir: Path) -> dict[str, dict[str, Any]]:
    meta_path = input_dir / "metadata.json"
    if not meta_path.is_file():
        return {}
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {str(k): v for k, v in data.items() if isinstance(v, dict)}
        print(f"WARNING: {meta_path} must be a JSON object; ignoring.", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        print(f"WARNING: Could not parse {meta_path}: {exc}", file=sys.stderr)
    return {}


def convert_image(
    src_path: Path,
    out_path: Path,
    max_dim: int,
    quality: int,
    lossless: bool,
) -> tuple[tuple[int, int], tuple[int, int], int, int]:
    """Convert a single image to WebP without cropping."""
    orig_bytes = src_path.stat().st_size
    with Image.open(src_path) as img:
        img = ImageOps.exif_transpose(img)
        orig_size = img.size

        # Preserve transparency when present; convert palette/CMYK/other modes cleanly.
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
        elif img.mode != "RGB":
            img = img.convert("RGB")

        # Proportional resize only — NEVER crops edges or watermarks.
        if max_dim > 0 and (img.width > max_dim or img.height > max_dim):
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

        new_size = img.size
        out_path.parent.mkdir(parents=True, exist_ok=True)
        save_kwargs: dict[str, Any] = {"format": "WEBP", "method": 6}
        if lossless:
            save_kwargs["lossless"] = True
        else:
            save_kwargs["quality"] = quality
        img.save(out_path, **save_kwargs)

    new_bytes = out_path.stat().st_size
    return orig_size, new_size, orig_bytes, new_bytes


def unique_out_name(slug: str, used: set[str]) -> str:
    candidate = f"{slug}.webp"
    if candidate not in used:
        used.add(candidate)
        return candidate
    idx = 2
    while f"{slug}_{idx}.webp" in used:
        idx += 1
    candidate = f"{slug}_{idx}.webp"
    used.add(candidate)
    return candidate


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compress raw clinical images into uncropped .webp files and emit media[] JSON blocks."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"Directory containing raw images (default: {DEFAULT_INPUT})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output directory for .webp files (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--max-dim",
        type=int,
        default=1280,
        help="Maximum width or height in pixels; aspect ratio preserved, never cropped (0 to disable). Default: 1280",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=82,
        help="WebP compression quality (1-100). Default: 82",
    )
    parser.add_argument(
        "--lossless",
        action="store_true",
        help="Save lossless WebP (useful for fine line ECG tracings if needed).",
    )
    parser.add_argument(
        "--src-prefix",
        default="./images",
        help="Path prefix used inside emitted media[].src (default: ./images)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_dir: Path = args.input
    output_dir: Path = args.output
    src_prefix = args.src_prefix.rstrip("/\\")

    if not input_dir.is_dir():
        print(
            f"Input directory not found: {input_dir}\n"
            f"Create it and place raw clinical images inside, then re-run:\n"
            f'  mkdir "{input_dir}"',
            file=sys.stderr,
        )
        return 1

    raw_files = sorted(
        p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
    )
    if not raw_files:
        print(f"No supported image files found in {input_dir}.")
        print(f"Supported extensions: {', '.join(sorted(SUPPORTED_EXTS))}")
        return 0

    metadata = load_metadata(input_dir)
    used_names: set[str] = set()
    grouped: dict[str, list[dict[str, Any]]] = {}
    errors = 0

    print(f"Processing {len(raw_files)} image(s) from {input_dir} -> {output_dir}")
    print("-" * 72)

    for src_path in raw_files:
        meta = metadata.get(src_path.name) or metadata.get(src_path.stem) or {}
        slug = slugify_stem(src_path.name)
        out_name = unique_out_name(slug, used_names)
        out_path = output_dir / out_name

        try:
            orig_size, new_size, orig_bytes, new_bytes = convert_image(
                src_path=src_path,
                out_path=out_path,
                max_dim=args.max_dim,
                quality=max(1, min(100, args.quality)),
                lossless=args.lossless,
            )
        except Exception as exc:  # noqa: BLE001
            errors += 1
            print(f"[FAIL] {src_path.name}: {exc}", file=sys.stderr)
            continue

        pct = (1 - (new_bytes / orig_bytes)) * 100 if orig_bytes else 0.0
        print(
            f"[OK] {src_path.name} -> {out_path.name} | "
            f"{orig_size[0]}x{orig_size[1]} -> {new_size[0]}x{new_size[1]} (uncropped) | "
            f"{orig_bytes / 1024:.1f} KB -> {new_bytes / 1024:.1f} KB ({pct:+.1f}%)"
        )

        entry: dict[str, Any] = {
            "src": f"{src_prefix}/{out_name}",
            "alt": meta.get("alt") or title_from_slug(slug),
            "sourceName": meta.get("sourceName") or "TODO: Source Name (e.g. DermNet NZ)",
            "license": meta.get("license") or "TODO: License (e.g. CC BY-NC-ND 3.0 NZ)",
            "attributionUrl": meta.get("attributionUrl") or "https://TODO-source-url",
            "preserveUncropped": is_diagnostic_or_watermarked(src_path.name, meta),
        }

        target = meta.get("moduleId") or "UNASSIGNED"
        if meta.get("briefingId"):
            target = f"{target} :: {meta['briefingId']}"
        grouped.setdefault(target, []).append(entry)

    print("-" * 72)
    print("\nReady-to-paste media[] JSON blocks:\n")
    for target, items in grouped.items():
        print(f"// Target: {target}")
        print(json.dumps({"media": items}, indent=2, ensure_ascii=False))
        print()

    if errors:
        print(f"Completed with {errors} error(s).", file=sys.stderr)
        return 1

    print("Reminder: Replace any TODO attribution fields before committing, and")
    print("validate updated packs/*.json files with: python -m json.tool <file>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
