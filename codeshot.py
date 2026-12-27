"""Render syntax-highlighted code and diff snapshots to polished PNG images.

CLI:
    python codeshot.py examples/images.json -d out

Each top-level block in the JSON file becomes one PNG. The file name comes from
the block's ``output`` value, or from the block name when ``output`` is omitted.
An optional ``_defaults`` block supplies shared options for every image.

Mark every code line with a two-character prefix:
    ``+ `` inserted, ``- `` deleted, ``  `` unchanged
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, field, fields
from typing import Any

from PIL import Image, ImageDraw, ImageFont

__version__ = "0.1.0"

# ---------- Themes: add your own entry to create a new look ----------
THEMES: dict[str, dict[str, str]] = {
    "dark": dict(
        bg="#0d1117",
        bar="#0d1117",
        border="#3d444d",
        text="#f0f6fc",
        muted="#9198a1",
        code="#a5d6ff",
        add="#12261e",
        add_num="#1c4328",
        delete="#25171c",
        delete_num="#542426",
        syntax="github-dark",
    ),
    "light": dict(
        bg="#ffffff",
        bar="#ffffff",
        border="#d1d9e0",
        text="#1f2328",
        muted="#59636e",
        code="#1f2328",
        add="#dafbe1",
        add_num="#aceebb",
        delete="#ffebe9",
        delete_num="#ffcecb",
        syntax="friendly",
    ),
}

FONT_NAME = "DejaVuSansMono.ttf"
FONT_CANDIDATES = (
    os.environ.get("CODESHOT_FONT", ""),
    "/usr/share/fonts/truetype/dejavu/" + FONT_NAME,
    "/data/data/com.termux/files/usr/share/fonts/" + FONT_NAME,
    "/data/data/com.termux/files/usr/share/fonts/TTF/" + FONT_NAME,
    "/usr/local/share/fonts/" + FONT_NAME,
    "/Library/Fonts/" + FONT_NAME,
    os.path.expanduser("~/Library/Fonts/" + FONT_NAME),
    "C:\\Windows\\Fonts\\DejaVuSansMono.ttf",
    FONT_NAME,
)


@dataclass
class Config:
    theme: str = "dark"
    colors: dict[str, str] = field(default_factory=dict)
    layout: list[str] = field(default_factory=lambda: ["header", "code"])
    title: str = "scan.sh"
    language: str = "bash"
    font_path: str = ""
    font_size: int = 18
    line_height: int = 28
    start_line: int = 1
    line_numbers: bool = True
    signs: bool = True
    radius: int = 14
    padding: int = 20
    width: int = 800
    scale: int = 2


def load_font(cfg: Config) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load the configured monospace font, or the best available fallback."""
    paths = ([cfg.font_path] if cfg.font_path else []) + list(FONT_CANDIDATES)
    for path in paths:
        if path and os.path.exists(path):
            return ImageFont.truetype(path, cfg.font_size * cfg.scale)
    return ImageFont.load_default()


def parse_rows(code: str, start: int) -> list[tuple[str, int | None, int | None, str]]:
    """Turn marked code into ``(sign, old_no, new_no, code)`` rows."""
    rows: list[tuple[str, int | None, int | None, str]] = []
    old = new = start
    for line in code.expandtabs(4).splitlines():
        marked = line[:2] in ("+ ", "- ", "  ")
        sign = line[:1] if (marked or line in ("+", "-")) else " "
        text = "" if line in ("+", "-") else (line[2:] if marked else line)
        rows.append(
            (sign, None if sign == "+" else old, None if sign == "-" else new, text)
        )
        old += sign != "+"
        new += sign != "-"
    return rows


def wrap_pieces(
    pieces: list[tuple[str, str]], limit: int
) -> list[list[tuple[str, str]]]:
    """Split colored pieces into lines of at most ``limit`` characters."""
    lines: list[list[tuple[str, str]]] = [[]]
    used = 0
    for value, color in pieces:
        while value:
            if used == limit:
                lines.append([])
                used = 0
            part, value = value[: limit - used], value[limit - used :]
            lines[-1].append((part, color))
            used += len(part)
    return lines


def layout_rows(
    rows: list[tuple[str, int | None, int | None, str]],
    cfg: Config,
    colors: dict[str, str],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> list[tuple[str, int | None, int | None, str, list[tuple[str, str]]]]:
    """Highlight every row and wrap it to the image width."""
    code_x = gutter(cfg, font)[1]
    char = font.getlength("0") / cfg.scale
    limit = max(int((cfg.width - code_x - cfg.padding) / char), 10)
    result = []
    for sign, old, new, code in rows:
        for i, line in enumerate(wrap_pieces(colorize(code, cfg, colors), limit)):
            if i == 0:
                result.append((sign, old, new, sign, line))
            else:
                result.append((sign, None, None, " ", line))
    return result


def colorize(code: str, cfg: Config, colors: dict[str, str]) -> list[tuple[str, str]]:
    """Split one line into ``(text, color)`` pieces."""
    if not cfg.language:
        return [(code, colors["code"])]
    from pygments import lex
    from pygments.lexers import get_lexer_by_name
    from pygments.styles import get_style_by_name

    style = get_style_by_name(colors["syntax"])
    lexer = get_lexer_by_name(cfg.language, stripnl=False, ensurenl=False)
    pieces = []
    # Some lexers need the trailing newline to recognize "//" comments.
    for token, value in lex(code + "\n", lexer):
        value = value.rstrip("\n")
        color = style.style_for_token(token)["color"]
        pieces.append((value, "#" + color if color else colors["text"]))
    return pieces


class Painter:
    def __init__(
        self,
        cfg: Config,
        colors: dict[str, str],
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        width: int,
        height: int,
    ) -> None:
        self.cfg, self.c, self.font, self.width = cfg, colors, font, width
        s = cfg.scale
        self.img = Image.new("RGBA", (width * s, height * s), colors["bg"])
        self.d = ImageDraw.Draw(self.img)

    def rect(self, x1: float, y1: float, x2: float, y2: float, fill: str) -> None:
        s = self.cfg.scale
        self.d.rectangle((x1 * s, y1 * s, x2 * s, y2 * s), fill=fill)

    def text(
        self, x: float, y: float, value: str, color: str, anchor: str = "lm"
    ) -> float:
        s = self.cfg.scale
        self.d.text((x * s, y * s), value, font=self.font, fill=color, anchor=anchor)
        return x + self.font.getlength(value) / s

    def text_width(self, value: str) -> float:
        return self.font.getlength(value) / self.cfg.scale


# ---------- Blocks: (height function, draw function) ----------
def bar_height(cfg: Config, rows: Any) -> int:
    return cfg.line_height * 2


def draw_bar(p: Painter, y: float, value: str) -> None:
    h = bar_height(p.cfg, None)
    p.rect(0, y, p.width, y + h, p.c["bar"])
    p.text(p.cfg.padding, y + h / 2, value, p.c["text"])


def draw_header(p: Painter, y: float, rows: Any) -> None:
    draw_bar(p, y, p.cfg.title)
    h = bar_height(p.cfg, rows)
    p.rect(0, y + h - 1, p.width, y + h, p.c["border"])


def gutter(
    cfg: Config, font: ImageFont.FreeTypeFont | ImageFont.ImageFont
) -> tuple[float, float]:
    """Width of one number column and of the whole gutter."""
    digit = font.getlength("0") / cfg.scale
    column = digit * 6 if cfg.line_numbers else 0
    code_x = column * 2 + cfg.padding + (digit * 3 if cfg.signs else 0)
    return column, code_x


def code_height(cfg: Config, rows: Any) -> int:
    return len(rows) * cfg.line_height + cfg.padding


def draw_code(p: Painter, y: float, rows: Any) -> None:
    cfg, c = p.cfg, p.c
    column, code_x = gutter(cfg, p.font)
    y += cfg.padding / 2
    for sign, old, new, mark, pieces in rows:
        mid = y + cfg.line_height / 2
        kind = {"+": "add", "-": "delete"}.get(sign)
        if kind:
            p.rect(0, y, p.width, y + cfg.line_height, c[kind])
            p.rect(0, y, column * 2, y + cfg.line_height, c[kind + "_num"])
        if cfg.line_numbers:
            for i, number in enumerate((old, new)):
                if number is not None:
                    p.text(column * (i + 1) - 10, mid, str(number), c["muted"], "rm")
        if cfg.signs:
            p.text(column * 2 + cfg.padding / 2, mid, mark, c["text"])
        x = code_x
        for value, color in pieces:
            x = p.text(x, mid, value, color)
        y += cfg.line_height


BLOCKS = {
    "header": (bar_height, draw_header),
    "code": (code_height, draw_code),
}


def render(code: str, cfg: Config | None = None, output: str = "code.png") -> str:
    """Render ``code`` to a PNG file and return its path."""
    cfg = cfg or Config()
    colors = {**THEMES[cfg.theme], **cfg.colors}
    font = load_font(cfg)
    rows = parse_rows(code, cfg.start_line)
    rows = layout_rows(rows, cfg, colors, font)
    width = cfg.width
    height = sum(BLOCKS[name][0](cfg, rows) for name in cfg.layout)

    p = Painter(cfg, colors, font, width, height)
    y = 0
    for name in cfg.layout:
        height_fn, draw_fn = BLOCKS[name]
        draw_fn(p, y, rows)
        y += height_fn(cfg, rows)

    # Rounded corners and border
    s = cfg.scale
    box = (0, 0, p.img.width - 1, p.img.height - 1)
    mask = Image.new("L", p.img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        box, radius=cfg.radius * s, fill=255
    )
    p.d.rounded_rectangle(box, radius=cfg.radius * s, outline=colors["border"], width=s)
    p.img.putalpha(mask)

    p.img.save(output)
    return output


def render_all(json_path: str, out_dir: str = "out") -> list[str]:
    """Create one image for every top-level block of the JSON file."""
    with open(json_path, encoding="utf-8") as fh:
        data = json.load(fh)
    defaults = data.pop("_defaults", {})
    os.makedirs(out_dir, exist_ok=True)
    allowed = {f.name for f in fields(Config)}
    used: set[str] = set()
    created: list[str] = []
    for name, block in data.items():
        options = {**defaults, **block}
        # "output" is read from the block only, so images never share a name.
        options.pop("output", None)
        filename = block.get("output", name)
        code = options.pop("code", None)
        if code is None:
            raise SystemExit(f'Block "{name}" has no "code"')
        unknown = set(options) - allowed
        if unknown:
            raise SystemExit(f'Block "{name}" has unknown keys: {unknown}')
        if isinstance(code, list):
            code = "\n".join(code)
        if not filename.lower().endswith(".png"):
            filename += ".png"
        if filename in used:
            raise SystemExit(f'Two blocks use the same output: "{filename}"')
        used.add(filename)
        path = os.path.join(out_dir, filename)
        render(code, Config(**options), path)
        print("Generated:", path)
        created.append(path)
    return created


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("json_file", help="JSON file describing the images to render")
    ap.add_argument("-d", "--out-dir", default="out", help="output directory")
    ap.add_argument("--version", action="version", version=f"codeshot {__version__}")
    args = ap.parse_args(argv)
    render_all(args.json_file, args.out_dir)


if __name__ == "__main__":
    main()
