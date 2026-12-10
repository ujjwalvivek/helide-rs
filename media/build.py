#!/usr/bin/env python3
"""Builds Helide's media set: icons, the frameless mark, the wordmark, PNGs and ICOs.

Run from anywhere: python3 media/build.py. Needs rsvg-convert and ImageMagick (magick).
Every output is committed, so nothing else needs these tools.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

# The mark: Helix's helix glyph, turned 45 degrees. Path in a 24x24 box.
MARK = (
    "M16.75 11.482V1h2.5v3.75H23v2.5h-3.75v5.268l-.366.366l-6 6l-.366.366H8.5v-2.5h2.982"
    "l1.75-1.75L9 10.768l-1.75 1.75V23h-2.5v-3.75H1v-2.5h3.75v-5.268l.366-.366l6-6l.366-.366"
    "H15.5v2.5h-2.982L10.768 9L15 13.232z"
)

# Colour sets. green is the main one (the website's); amethyst is datacenter's.
VARIANTS = {
    "green": {"bg": "#091610", "ink": "#67e4b0", "muted": "#2f8f6b"},
    "amethyst": {"bg": "#0a0017", "ink": "#c98ae6", "muted": "#5a4a70"},
}
# The wordmark for light backgrounds, in the green set's dark inks.
LIGHT = {"ink": "#0c463c", "muted": "#57a174"}

# The welcome screen's wordmark (helix-term/src/ui/welcome.rs), drawn cell by cell.
WORDMARK = [
    "██╗  ██╗███████╗██╗     ██╗██████╗ ███████╗",
    "██║  ██║██╔════╝██║     ██║██╔══██╗██╔════╝",
    "███████║█████╗  ██║     ██║██║  ██║█████╗  ",
    "██╔══██║██╔══╝  ██║     ██║██║  ██║██╔══╝  ",
    "██║  ██║███████╗███████╗██║██████╔╝███████╗",
    "╚═╝  ╚═╝╚══════╝╚══════╝╚═╝╚═════╝ ╚══════╝",
]
CELL_W, CELL_H = 12, 24
LINE, GAP = 1.6, 2.6

PNG_SIZES = [16, 24, 32, 48, 64, 128, 256, 512, 1024]
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]


def icon(colors: dict, frame: bool) -> str:
    """The square icon: the mark on the background, framed or full-bleed (the frameless one is
    for places that round the corners themselves, such as iOS)."""
    border = (
        f'  <rect x="12" y="12" width="488" height="488" fill="none" stroke="{colors["ink"]}" '
        'stroke-width="24"/>\n'
        if frame
        else ""
    )
    scale = 16 if frame else 15
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img">\n'
        "  <title>Helide</title>\n"
        f'  <rect width="512" height="512" fill="{colors["bg"]}"/>\n'
        f"{border}"
        f'  <g transform="translate(256, 256) rotate(-45) scale({scale})">\n'
        f'    <path fill="{colors["ink"]}" fill-rule="evenodd" clip-rule="evenodd" '
        f'transform="translate(-12, -12)" d="{MARK}"/>\n'
        "  </g>\n"
        "</svg>\n"
    )


# The glyph's cut-out mark, drawn on the pixel grid of an 18 px square: "#" is cut out. At
# panel sizes the smooth mark blurs, so the glyph is pixel art, crisp at 22 px and multiples.
GLYPH = [
    "..................",
    "..................",
    ".....##....##.....",
    "......##..##......",
    ".......####.......",
    "......##..##......",
    ".....##....##.....",
    ".....##....##.....",
    ".....########.....",
    ".....########.....",
    ".....##....##.....",
    ".....##....##.....",
    "......##..##......",
    ".......####.......",
    "......##..##......",
    ".....##....##.....",
    "..................",
    "..................",
]


def glyph() -> str:
    """The frameless icon in one colour, for monochrome icon themes: a solid square with the
    mark cut out, in a 22 px box (the square fills 84% of it, like YAMIS-style panel icons). It
    follows the desktop's colour scheme (KDE's ColorScheme-Text), green where nothing sets one."""
    holes = "".join(
        f"M{x + 2} {y + 2}h1v1h-1z"
        for y, row in enumerate(GLYPH)
        for x, cell in enumerate(row)
        if cell == "#"
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22">\n'
        '  <style id="current-color-scheme" type="text/css">'
        f'.ColorScheme-Text {{color:{VARIANTS["green"]["ink"]}}}</style>\n'
        '  <path class="ColorScheme-Text" fill="currentColor" fill-rule="evenodd" '
        f'd="M2 2h18v18h-18z{holes}"/>\n'
        "</svg>\n"
    )


# Box-drawing characters as arms from the cell centre: (horizontal, vertical), -1 left/up,
# +1 right/down, 0 none; a straight line has both ends on one axis.
BOX = {
    "═": "h",
    "║": "v",
    "╗": (-1, 1),
    "╔": (1, 1),
    "╝": (-1, -1),
    "╚": (1, -1),
}


def box_paths(char: str, x: float, y: float) -> list[str]:
    cx, cy = x + CELL_W / 2, y + CELL_H / 2
    kind = BOX[char]
    if kind == "h":
        return [f"M{x} {cy - GAP}H{x + CELL_W}", f"M{x} {cy + GAP}H{x + CELL_W}"]
    if kind == "v":
        return [f"M{cx - GAP} {y}V{y + CELL_H}", f"M{cx + GAP} {y}V{y + CELL_H}"]
    h, v = kind
    edge_x = cx + h * CELL_W / 2
    edge_y = cy + v * CELL_H / 2
    paths = []
    # The outer line turns on the far side of the centre, the inner one on the near side.
    for side in (-1, 1):
        turn_x = cx - side * h * GAP
        turn_y = cy - side * v * GAP
        paths.append(f"M{edge_x} {turn_y}H{turn_x}V{edge_y}")
    return paths


def wordmark(ink: str, muted: str) -> str:
    rows, cols = len(WORDMARK), max(len(line) for line in WORDMARK)
    pad = 4
    width, height = cols * CELL_W + 2 * pad, rows * CELL_H + 2 * pad
    blocks, lines = [], []
    for row, text in enumerate(WORDMARK):
        for col, char in enumerate(text):
            x, y = pad + col * CELL_W, pad + row * CELL_H
            if char == "█":
                blocks.append(f"M{x} {y}h{CELL_W}v{CELL_H}h-{CELL_W}z")
            elif char in BOX:
                lines.extend(box_paths(char, x, y))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">\n'
        "  <title>Helide</title>\n"
        f'  <path fill="none" stroke="{muted}" stroke-width="{LINE}" stroke-linecap="square" '
        f'd="{"".join(lines)}"/>\n'
        f'  <path fill="{ink}" d="{"".join(blocks)}"/>\n'
        "</svg>\n"
    )


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def png(svg: Path, out: Path, size: int) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["rsvg-convert", "-w", str(size), "-h", str(size), str(svg), "-o", str(out)], check=True
    )


def ico(pngs: list[Path], out: Path) -> None:
    subprocess.run(["magick", *map(str, pngs), str(out)], check=True)


def main() -> None:
    svg_dir, png_dir = HERE / "svg", HERE / "png"
    for name, colors in VARIANTS.items():
        suffix = "" if name == "green" else f"-{name}"
        for kind, frame in (("", True), ("-mark", False)):
            svg = svg_dir / f"helide{suffix}{kind}.svg"
            write(svg, icon(colors, frame))
            sizes = PNG_SIZES if kind == "" else [180, 512, 1024]
            for size in sizes:
                png(svg, png_dir / f"helide{suffix}{kind}-{size}.png", size)
        write(svg_dir / f"helide{suffix}-wordmark.svg", wordmark(colors["ink"], colors["muted"]))
        ico(
            [png_dir / f"helide{suffix}-{size}.png" for size in ICO_SIZES],
            HERE / f"helide{suffix}.ico",
        )
    write(svg_dir / "helide-wordmark-light.svg", wordmark(LIGHT["ink"], LIGHT["muted"]))
    write(svg_dir / "helide-glyph.svg", glyph())
    subprocess.run(
        ["rsvg-convert", "-w", "1032", str(svg_dir / "helide-wordmark.svg"),
         "-o", str(png_dir / "helide-wordmark.png")],
        check=True,
    )

    # Copies where the repo's packaging and site expect them.
    shutil.copy(svg_dir / "helide.svg", REPO / "www" / "helide.svg")
    shutil.copy(svg_dir / "helide.svg", REPO / "book" / "theme" / "favicon.svg")
    shutil.copy(png_dir / "helide-256.png", REPO / "contrib" / "helide.png")
    shutil.copy(png_dir / "helide-32.png", REPO / "book" / "theme" / "favicon.png")
    shutil.copy(HERE / "helide.ico", REPO / "contrib" / "helide.ico")


if __name__ == "__main__":
    main()
