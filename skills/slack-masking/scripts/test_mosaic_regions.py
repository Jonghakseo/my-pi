#!/usr/bin/env python3
"""Small deterministic checks for mosaic_regions.py."""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

from PIL import Image

from mosaic_regions import default_output_path, load_regions, process_image


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        source = root / "slack sample.png"
        config = root / "regions.json"

        image = Image.new("RGB", (48, 32))
        for y in range(image.height):
            for x in range(image.width):
                image.putpixel((x, y), ((x * 5) % 256, (y * 9) % 256, ((x + y) * 7) % 256))
        image.save(source)
        original_hash = digest(source)
        original_pixels = Image.open(source).copy()

        config.write_text(
            json.dumps(
                {
                    "block_size": 8,
                    "regions": [
                        {"box": [4, 4, 20, 20], "label": "profile"},
                        {"box": [24, 8, 44, 24], "label": "person-name", "block_size": 6},
                    ],
                }
            ),
            encoding="utf-8",
        )

        regions = load_regions(config)
        output = default_output_path(source)
        process_image(source, output, regions)

        assert output.exists(), "output was not created"
        assert digest(source) == original_hash, "source image changed"
        result = Image.open(output)
        assert result.getpixel((0, 0)) == original_pixels.getpixel((0, 0)), "outside region changed"
        assert result.getpixel((8, 8)) != original_pixels.getpixel((8, 8)), "first region was not mosaicked"
        assert result.getpixel((30, 12)) != original_pixels.getpixel((30, 12)), "second region was not mosaicked"

        try:
            process_image(source, output, regions)
        except ValueError as exc:
            assert "already exists" in str(exc)
        else:
            raise AssertionError("existing output should require overwrite=True")

        process_image(source, output, regions, overwrite=True)
        print("ok: original preserved, regions mosaicked, overwrite guard works")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
