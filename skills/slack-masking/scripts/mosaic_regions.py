#!/usr/bin/env python3
"""Apply strong, local-only mosaic redaction to rectangular image regions."""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover - environment dependent
    raise SystemExit("Pillow is required: python3 -m pip install Pillow") from exc


@dataclass(frozen=True)
class Region:
    box: tuple[int, int, int, int]
    block_size: int
    label: str = ""


def _positive_block_size(value: Any, *, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 2 <= value <= 64:
        raise ValueError(f"{context} block_size must be an integer between 2 and 64")
    return value


def _parse_box(value: Any, *, index: int) -> tuple[int, int, int, int]:
    if not isinstance(value, list) or len(value) != 4:
        raise ValueError(f"region {index} box must be [left, top, right, bottom]")
    if any(isinstance(item, bool) or not isinstance(item, int) for item in value):
        raise ValueError(f"region {index} box values must be integers")
    left, top, right, bottom = value
    if left < 0 or top < 0 or right <= left or bottom <= top:
        raise ValueError(f"region {index} has invalid box coordinates: {value}")
    return left, top, right, bottom


def load_regions(path: Path) -> list[Region]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"regions file does not exist: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in regions file {path}: {exc}") from exc

    if isinstance(payload, list):
        default_block = 8
        raw_regions = payload
    elif isinstance(payload, dict):
        default_block = _positive_block_size(payload.get("block_size", 8), context="default")
        raw_regions = payload.get("regions")
    else:
        raise ValueError("regions JSON must be an object or an array")

    if not isinstance(raw_regions, list) or not raw_regions:
        raise ValueError("regions must be a non-empty array")

    regions: list[Region] = []
    for index, raw in enumerate(raw_regions, start=1):
        if isinstance(raw, list):
            box = _parse_box(raw, index=index)
            regions.append(Region(box=box, block_size=default_block))
            continue
        if not isinstance(raw, dict):
            raise ValueError(f"region {index} must be an object or coordinate array")
        box = _parse_box(raw.get("box"), index=index)
        block = _positive_block_size(raw.get("block_size", default_block), context=f"region {index}")
        label = raw.get("label", "")
        if not isinstance(label, str):
            raise ValueError(f"region {index} label must be a string")
        regions.append(Region(box=box, block_size=block, label=label))
    return regions


def default_output_path(input_path: Path) -> Path:
    return input_path.with_name(f"{input_path.stem}_마스킹{input_path.suffix}")


def _mosaic_region(image: Image.Image, region: Region) -> None:
    left, top, right, bottom = region.box
    if left >= image.width or top >= image.height:
        raise ValueError(f"region is outside image bounds: {region.box} for {image.width}x{image.height}")
    right = min(right, image.width)
    bottom = min(bottom, image.height)
    width, height = right - left, bottom - top
    if width <= 0 or height <= 0:
        raise ValueError(f"region becomes empty after clipping: {region.box}")

    crop = image.crop((left, top, right, bottom))
    reduced = crop.resize(
        (max(1, math.ceil(width / region.block_size)), max(1, math.ceil(height / region.block_size))),
        Image.Resampling.BOX,
    )
    pixelated = reduced.resize((width, height), Image.Resampling.NEAREST)
    image.paste(pixelated, (left, top, right, bottom))


def process_image(input_path: Path, output_path: Path, regions: list[Region], *, overwrite: bool = False) -> None:
    if not input_path.is_file():
        raise ValueError(f"input image does not exist: {input_path}")
    if input_path.resolve() == output_path.resolve():
        raise ValueError("output path must differ from input path; the original must be preserved")
    if output_path.exists() and not overwrite:
        raise ValueError(f"output already exists: {output_path} (use --overwrite to replace it)")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(input_path) as source:
        image = source.convert("RGBA" if "A" in source.getbands() else "RGB")
        for region in regions:
            _mosaic_region(image, region)

        suffix = output_path.suffix.lower()
        if suffix in {".jpg", ".jpeg"}:
            image.convert("RGB").save(output_path, quality=95)
        elif suffix == ".webp":
            image.save(output_path, quality=95)
        else:
            image.save(output_path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Mosaic selected rectangular regions while preserving the original image.")
    parser.add_argument("input", type=Path, help="Input screenshot path")
    parser.add_argument("--regions", required=True, type=Path, help="JSON file containing mosaic regions")
    parser.add_argument("--output", type=Path, help="Output path; defaults to <stem>_마스킹<suffix>")
    parser.add_argument("--overwrite", action="store_true", help="Replace an existing output file")
    parser.add_argument("--dry-run", action="store_true", help="Validate input and regions without writing an image")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        regions = load_regions(args.regions)
        output = args.output or default_output_path(args.input)
        if args.dry_run:
            if not args.input.is_file():
                raise ValueError(f"input image does not exist: {args.input}")
            with Image.open(args.input) as image:
                for region in regions:
                    left, top, _, _ = region.box
                    if left >= image.width or top >= image.height:
                        raise ValueError(f"region is outside image bounds: {region.box} for {image.width}x{image.height}")
            print(json.dumps({"input": str(args.input), "output": str(output), "regions": len(regions)}, ensure_ascii=False))
            return 0
        process_image(args.input, output, regions, overwrite=args.overwrite)
        print(output)
        return 0
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
