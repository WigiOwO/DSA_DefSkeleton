"""Convert raw car silhouette PNGs into flat white RGBA sprites in assets/cars/.

Usage:
    py -3.11 tools/make_silhouettes.py
    py -3.11 tools/make_silhouettes.py --input raw_cars --output assets/cars
"""

import argparse
from pathlib import Path
from PIL import Image, ImageOps


def convert_to_white_silhouette(source_path: Path, dest_path: Path) -> tuple[str, tuple[int, int]]:
    """Convert a source PNG into a pure-white (255, 255, 255) RGBA silhouette.

    - If the source image already uses transparency (alpha < 250 anywhere),
      its alpha channel is preserved and RGB is normalized to pure white.
    - Otherwise (solid black silhouette on a white background), alpha is computed
      from luminance (`alpha = 255 - luminance`) so white backgrounds and
      interior cutouts become transparent while dark car shapes stay opaque
      with smooth anti-aliased edges.
    """
    with Image.open(source_path) as raw_image:
        rgba_image = raw_image.convert("RGBA")
        existing_alpha = rgba_image.getchannel("A")
        min_alpha, _ = existing_alpha.getextrema()

        if min_alpha < 250:
            # Source already carries an alpha mask; keep it and normalize RGB to white.
            final_alpha = existing_alpha
            mode_used = "alpha-preserved"
        else:
            # Solid black-on-white artwork: invert luminance to form smooth alpha.
            luminance = raw_image.convert("L")
            final_alpha = ImageOps.invert(luminance)
            mode_used = "luminance-inverted"

        pure_white = Image.new("L", rgba_image.size, 255)
        silhouette = Image.merge("RGBA", (pure_white, pure_white, pure_white, final_alpha))
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        silhouette.save(dest_path, format="PNG")
        return mode_used, silhouette.size


def process_directory(input_dir: Path, output_dir: Path) -> list[tuple[str, str, tuple[int, int]]]:
    """Process all PNG files from input_dir and save silhouettes to output_dir."""
    if not input_dir.exists():
        raise FileNotFoundError(f"Input folder does not exist: {input_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)
    png_files = sorted(input_dir.glob("*.png"))
    results: list[tuple[str, str, tuple[int, int]]] = []

    for source_path in png_files:
        dest_path = output_dir / source_path.name.lower()
        mode_used, size = convert_to_white_silhouette(source_path, dest_path)
        results.append((dest_path.name, mode_used, size))

    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert raw car PNGs into white RGBA silhouettes for pygame tinting."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("raw_cars"),
        help="Directory containing source car PNGs (default: raw_cars).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("assets/cars"),
        help="Directory to write processed white silhouettes (default: assets/cars).",
    )
    args = parser.parse_args()

    results = process_directory(args.input, args.output)
    if not results:
        print(f"No PNG files found in {args.input}.")
        return

    print(f"Converted {len(results)} car sprites into {args.output}:")
    for filename, mode_used, size in results:
        print(f"  - {filename}: {size[0]}x{size[1]} ({mode_used})")


if __name__ == "__main__":
    main()
