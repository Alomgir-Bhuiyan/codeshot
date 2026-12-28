"""Modular, configurable code diff images.

CLI: python codeshot.py images.json -d out_folder

Every top-level block in the JSON becomes one PNG. Its file name is the
block's "output" value, or the block name if "output" is missing.
The optional "_defaults" block is shared by all of them.

Mark every line with a two character prefix:
  "+ " inserted, "- " deleted, "  " unchanged
"""
import argparse
import difflib
import json
import os
import re
from dataclasses import dataclass, field, fields

from PIL import Image, ImageDraw, ImageFont

__version__ = "1.0.0"

# ---------- Themes: add your own entry to create a new look ----------
THEMES = {
    "dark": dict(bg="#0d1117", bar="#151b23", border="#3d444d",
                 text="#f0f6fc", muted="#9198a1", code="#a5d6ff",
                 add_word="#1f572d", delete_word="#7d2f2f",
                 add="#12261e", add_num="#1c4328",
                 delete="#25171c", delete_num="#542426",
                 syntax="github-dark"),
    "light": dict(bg="#ffffff", bar="#f6f8fa", border="#d1d9e0",
                  text="#1f2328", muted="#59636e", code="#1f2328",
                  add_word="#abf2bc", delete_word="#ffc1bc",
                  add="#dafbe1", add_num="#aceebb",
                  delete="#ffebe9", delete_num="#ffcecb",
                  syntax="friendly"),
}


@dataclass
class Config:
    theme: str = "dark"
    colors: dict = field(default_factory=dict)  # override any theme color
    layout: list = field(default_factory=lambda: ["header", "code"])
    title: str = "scan.sh"
    language: str = "bash"      # any Pygments name; empty = single color
    font_path: str = ""         # any monospace .ttf file
    font_size: int = 18
    line_height: int = 28
    start_line: int = 1
    line_numbers: bool = True
    signs: bool = True
    buttons: list = field(default_factory=lambda: [
        "view", "menu"])        # decorative
    word_diff: bool = True      # highlight the changed part of a line
    word_radius: int = 4        # corner radius of that highlight
    radius: int = 14
    padding: int = 20
    width: int = 800            # tablet width; long lines wrap
    scale: int = 2


FONT_DIRS = ("/system/fonts",
             "/data/data/com.termux/files/usr/share/fonts",
             "/data/data/com.termux/files/usr/share/fonts/TTF",
             "/usr/share/fonts/truetype/liberation",
             "/usr/share/fonts/truetype/dejavu",
             "/usr/share/fonts/TTF",
             "/Library/Fonts",
             "/System/Library/Fonts/Supplemental",
             "C:/Windows/Fonts")
MONO_FONTS = ("DroidSansMono.ttf", "LiberationMono-Regular.ttf",
              "DejaVuSansMono.ttf")


def find_font(names, extra=""):
    paths = [extra] + [os.path.join(d, n) for n in names for d in FONT_DIRS]
    return next((p for p in paths if p and os.path.exists(p)), "")


def open_font(path, size):
    """Open a font file, or Pillow's built-in font if none was found."""
    if path:
        return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def load_font(cfg):
    custom = cfg.font_path or os.environ.get("CODESHOT_FONT", "")
    return open_font(find_font(MONO_FONTS, custom), cfg.font_size * cfg.scale)


def parse_rows(code, start):
    """Turn marked code into (sign, old_no, new_no, code) rows."""
    rows, old, new = [], start, start
    for line in code.expandtabs(4).splitlines():
        sign = line[:1] if line[:2] in ("+ ", "- ", "  ", "+", "-") else " "
        text = line[2:] if line[:2] in ("+ ", "- ", "  ") else line
        if line in ("+", "-"):
            text = ""
        rows.append((sign, None if sign == "+" else old,
                     None if sign == "-" else new, text))
        old += sign != "+"
        new += sign != "-"
    return rows


def changed_ranges(rows):
    """Map row index -> [(start, end)] character ranges that really changed."""
    result, i = {}, 0
    while i < len(rows):
        j = i
        while j < len(rows) and rows[j][0] == "-":
            j += 1
        k = j
        while k < len(rows) and rows[k][0] == "+":
            k += 1
        # Pair the 1st deleted line with the 1st added line, and so on
        for old, new in zip(range(i, j), range(j, k)):
            a = re.findall(r"\w+|\s+|.", rows[old][3])
            b = re.findall(r"\w+|\s+|.", rows[new][3])
            m = difflib.SequenceMatcher(None, a, b, autojunk=False)
            if m.ratio() < 0.35:  # completely different lines: no highlight
                continue
            for tag, a1, a2, b1, b2 in m.get_opcodes():
                if tag == "equal":
                    continue
                for row, words, x, y in ((old, a, a1, a2), (new, b, b1, b2)):
                    if x < y:
                        start = len("".join(words[:x]))
                        end = len("".join(words[:y]))
                        result.setdefault(row, []).append((start, end))
        i = max(k, i + 1)
    return result


def wrap_pieces(pieces, limit):
    """Split colored pieces into lines of at most `limit` characters."""
    lines, used = [[]], 0
    for value, color in pieces:
        while value:
            if used == limit:
                lines.append([])
                used = 0
            part, value = value[:limit - used], value[limit - used:]
            lines[-1].append((part, color))
            used += len(part)
    return lines


def layout_rows(rows, cfg, colors, font):
    """Highlight every row and wrap it to the image width."""
    code_x = gutter(cfg, font)[1]
    char = font.getlength("0") / cfg.scale
    limit = max(int((cfg.width - code_x - cfg.padding) / char), 10)
    result = []
    ranges = changed_ranges(rows) if cfg.word_diff else {}
    for index, (sign, old, new, code) in enumerate(rows):
        lines = wrap_pieces(colorize(code, cfg, colors), limit)
        for i, line in enumerate(lines):
            offset = i * limit
            marks = [(max(a - offset, 0), min(b - offset, limit))
                     for a, b in ranges.get(index, [])
                     if a < offset + limit and b > offset]
            if i == 0:
                result.append((sign, old, new, sign, line, marks))
            else:
                result.append((sign, None, None, " ", line, marks))
    return result


def colorize(code, cfg, colors):
    """Split one line into (text, color) pieces."""
    if not cfg.language:
        return [(code, colors["code"])]
    from pygments import lex
    from pygments.lexers import get_lexer_by_name
    from pygments.styles import get_style_by_name
    style = get_style_by_name(colors["syntax"])
    lexer = get_lexer_by_name(cfg.language, stripnl=False, ensurenl=False)
    pieces = []
    # Some lexers need the trailing newline to recognise "//" comments
    for token, value in lex(code + "\n", lexer):
        value = value.rstrip("\n")
        color = style.style_for_token(token)["color"]
        pieces.append((value, "#" + color if color else colors["text"]))
    return pieces


class Painter:
    def __init__(self, cfg, colors, font, width, height):
        self.cfg, self.c, self.font, self.width = cfg, colors, font, width
        s = cfg.scale
        self.img = Image.new("RGBA", (width * s, height * s), colors["bg"])
        self.d = ImageDraw.Draw(self.img)

    def rect(self, x1, y1, x2, y2, fill):
        s = self.cfg.scale
        self.d.rectangle((x1 * s, y1 * s, x2 * s, y2 * s), fill=fill)

    def text(self, x, y, value, color, anchor="lm"):
        s = self.cfg.scale
        self.d.text((x * s, y * s), value, font=self.font, fill=color,
                    anchor=anchor)
        return x + self.font.getlength(value) / s

    def text_width(self, value):
        return self.font.getlength(value) / self.cfg.scale


# ---------- File header (the buttons are drawings only) ----------
def ui_font(cfg, size, bold=False):
    """Roboto (Android UI font) if present, otherwise DejaVu."""
    fallback = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    font = open_font(
        find_font(("Roboto-Regular.ttf", "Roboto[wdth,wght].ttf", fallback)),
        size * cfg.scale)
    try:  # Roboto is often a variable font: pick the weight by axis
        values = []
        for axis in font.get_variation_axes():
            value = axis["default"]
            if axis["name"] in (b"Weight", "Weight"):
                value = 700 if bold else 400
            values.append(value)
        font.set_variation_by_axes(values)
    except (OSError, AttributeError):
        pass  # not a variable font
    return font


def header_height(cfg, rows):
    return 48


def line(p, *points, color=None):
    s = p.cfg.scale
    p.d.line([v * s for v in points], fill=color or p.c["muted"],
             width=int(1.5 * s), joint="curve")


def box(p, x1, y1, x2, y2, fill=None, outline=None, radius=5):
    s = p.cfg.scale
    p.d.rounded_rectangle((x1 * s, y1 * s, x2 * s, y2 * s), radius=radius * s,
                          fill=fill, outline=outline, width=s)


def label(p, x, y, value, font, color, anchor="lm"):
    s = p.cfg.scale
    p.d.text((x * s, y * s), value, font=font, fill=color, anchor=anchor)
    return font.getlength(value) / s


# Each button draws itself so that it ends at x and returns its width
def button_view(p, x, y):
    box(p, x - 58, y - 13, x, y + 13, outline=p.c["border"])
    box(p, x - 57, y - 12, x - 29, y + 12, fill=p.c["border"], radius=4)
    line(p, x - 45, y - 5, x - 50, y, x - 45, y + 5)    # "<"
    line(p, x - 41, y - 5, x - 36, y, x - 41, y + 5)    # ">"
    box(p, x - 20, y - 7, x - 9, y + 7, outline=p.c["muted"], radius=2)
    return 58


def button_menu(p, x, y):
    s = p.cfg.scale
    for dx in (4, 10, 16):
        p.d.ellipse([(x - dx - 1.8) * s, (y - 1.8) * s,
                     (x - dx + 1.8) * s, (y + 1.8) * s], fill=p.c["muted"])
    return 20


BUTTONS = {"view": button_view, "menu": button_menu}


def draw_header(p, y, rows):
    cfg, c = p.cfg, p.c
    h = header_height(cfg, rows)
    mid = y + h / 2
    p.rect(0, y, p.width, y + h, c["bar"])
    p.rect(0, y + h - 1, p.width, y + h, c["border"])

    # Right side, placed from the right edge toward the left
    x = p.width - 12
    for name in reversed(cfg.buttons):
        x -= BUTTONS[name](p, x, mid) + 8

    # Change counters and the five small squares
    added = sum(r[3] == "+" for r in rows if r[1] is None and r[2])
    deleted = sum(r[3] == "-" for r in rows if r[1])
    total = max(added + deleted, 1)
    green, red = 5 * added // total, 5 * deleted // total
    for i in reversed(range(5)):
        color = ("#3fb950" if i < green else
                 "#f85149" if i < green + red else c["border"])
        p.rect(x - 8, mid - 4, x, mid + 4, color)
        x -= 10
    bold = ui_font(cfg, 12, bold=True)
    for value, color in ((f"-{deleted}", "#f85149"), (f"+{added}", "#3fb950")):
        x -= 6
        x -= label(p, x, mid, value, bold, color, "rm")

    # Left side: chevron, path, copy and expand icons
    line(p, 16, mid - 3, 21, mid + 2, 26, mid - 3)
    mono = ui_mono(cfg)
    room = x - 40 - 60
    path = cfg.title
    if mono.getlength(path) / cfg.scale > room:
        while path and mono.getlength(path + "…") / cfg.scale > room:
            path = path[:-1]
        path += "…"
    end = 36 + label(p, 36, mid, path, mono, c["text"]) + 12
    box(p, end + 3, mid - 7, end + 13, mid + 4, outline=c["muted"], radius=2)
    box(p, end, mid - 3, end + 9, mid + 8, fill=c["bar"], outline=c["muted"],
        radius=2)
    ex = end + 30
    line(p, ex - 4, mid - 5, ex, mid - 9, ex + 4, mid - 5)
    line(p, ex - 6, mid, ex + 6, mid)
    line(p, ex - 4, mid + 5, ex, mid + 9, ex + 4, mid + 5)


def ui_mono(cfg):
    return load_font(Config(font_path=cfg.font_path, font_size=13,
                            scale=cfg.scale))


def gutter(cfg, font):
    """Width of one number column and of the whole gutter."""
    digit = font.getlength("0") / cfg.scale
    column = digit * 6 if cfg.line_numbers else 0
    code_x = column * 2 + cfg.padding + (digit * 3 if cfg.signs else 0)
    return column, code_x


def code_height(cfg, rows):
    return len(rows) * cfg.line_height + cfg.padding


def draw_code(p, y, rows):
    cfg, c = p.cfg, p.c
    column, code_x = gutter(cfg, p.font)
    y += cfg.padding / 2
    for sign, old, new, mark, pieces, marks in rows:
        mid = y + cfg.line_height / 2
        kind = {"+": "add", "-": "delete"}.get(sign)
        if kind:
            p.rect(0, y, p.width, y + cfg.line_height, c[kind])
            p.rect(0, y, column * 2, y + cfg.line_height, c[kind + "_num"])
        if cfg.line_numbers:
            for i, number in enumerate((old, new)):
                if number is not None:
                    p.text(column * (i + 1) - 10, mid, str(number),
                           c["muted"], "rm")
        if cfg.signs:
            p.text(column * 2 + cfg.padding / 2, mid, mark, c["text"])
        char = p.text_width("0")
        for start, end in marks:
            box(p, code_x + start * char, y + 3, code_x + end * char,
                y + cfg.line_height - 3, fill=c[kind + "_word"],
                radius=cfg.word_radius)
        x = code_x
        for value, color in pieces:
            x = p.text(x, mid, value, color)
        y += cfg.line_height


BLOCKS = {
    "header": (header_height, draw_header),
    "code": (code_height, draw_code),
}


def render(code, cfg=None, output="code.png"):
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
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=cfg.radius * s,
                                           fill=255)
    p.d.rounded_rectangle(box, radius=cfg.radius * s,
                          outline=colors["border"], width=s)
    p.img.putalpha(mask)

    p.img.save(output)
    return output


def render_all(json_path, out_dir="out"):
    """Create one image for every block of a config object or list of objects."""
    with open(json_path, encoding="utf-8") as fh:
        data = json.load(fh)
    entries = data if isinstance(data, list) else [data]
    os.makedirs(out_dir, exist_ok=True)
    allowed = {f.name for f in fields(Config)}
    used = set()
    created = []
    for entry in entries:
        defaults = entry.get("_defaults", {})
        for name, block in entry.items():
            if name == "_defaults":
                continue
            options = {**defaults, **block}
            # "output" is read from the block only, so images never share a name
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
            created.append(path)
            print("Generated:", path)
    return created


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="codeshot",
        description="Render code and diff snapshots to PNG from a JSON file.")
    ap.add_argument("json_file", help="JSON config describing the images")
    ap.add_argument("-d", "--out-dir", default="out",
                    help="output folder (default: out)")
    ap.add_argument("--version", action="version",
                    version=f"%(prog)s {__version__}")
    args = ap.parse_args(argv)
    render_all(args.json_file, args.out_dir)


if __name__ == "__main__":
    main()

