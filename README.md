# codeshot

[![CI](https://github.com/Alomgir-Bhuiyan/codeshot/actions/workflows/ci.yml/badge.svg)](https://github.com/Alomgir-Bhuiyan/codeshot/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-green.svg)](https://www.python.org/)

Render syntax-highlighted code and diff snapshots to polished PNG images from a simple JSON config.

`codeshot` turns marked code snippets into shareable, high-resolution images: ideal for READMEs,
documentation, blog posts, release notes, pull-request summaries, and social posts. It is built on
[Pillow](https://python-pillow.org/) and [Pygments](https://pygments.org/), with no web service or
browser required.

## Features

- **Diff aware**: `+` / `-` / unchanged line markers, tinted line backgrounds, and dual old/new
  line-number gutters.
- **Syntax highlighting**: any [Pygments lexer](https://pygments.org/docs/lexers/) (`python`,
  `rust`, `bash`, `go`, ...) paired with a Pygments style.
- **Two built-in themes** (`dark`, `light`) with per-color overrides and custom theme support.
- **Automatic wrapping**: long lines wrap cleanly to the configured image width without losing
  syntax colors or line numbers.
- **Polished output**: header bar, rounded corners, subtle border, configurable padding and
  high-DPI (`scale`) rendering.
- **Batch rendering**: one JSON file can describe any number of images, sharing options via
  `_defaults`.
- **Portable**: runs on Linux, macOS, Windows, and Termux; works as a CLI or a Python library.
- **Standard packaging**: `pyproject.toml`, `requirements.txt`, unit tests, linting, and a GitHub
  Actions CI workflow.

## Examples

Trivy workflow diff (`examples/trivy-fix.png`, generated from `examples/images.json`):

![Trivy workflow diff](examples/trivy-fix.png)

Rust error handling diff (`examples/rust-error-handling.png`):

![Rust error handling diff](examples/rust-error-handling.png)

## Installation

Requires **Python 3.9+**.

### From source

```bash
git clone https://github.com/Alomgir-Bhuiyan/codeshot.git
cd codeshot
pip install -r requirements.txt
```

Run it directly as a module/script:

```bash
python codeshot.py examples/images.json -d out
```

### Install as a package (optional)

```bash
pip install .
codeshot examples/images.json -d out
```

For development, use an editable install:

```bash
pip install -e .
```

### Fonts

`codeshot` looks for `DejaVuSansMono.ttf` in common system font directories (Linux, Termux,
macOS, Windows) and falls back to Pillow's built-in default font if none is found. To force a
specific monospace font, set `font_path` in the config or the `CODESHOT_FONT` environment variable:

```bash
CODESHOT_FONT=/path/to/JetBrainsMono-Regular.ttf codeshot examples/images.json -d out
```

## Quick start

Create `shots.json`:

```json
{
  "_defaults": { "theme": "dark", "width": 800, "layout": ["header", "code"] },
  "hello": {
    "output": "hello.png",
    "title": "hello.py",
    "language": "python",
    "code": [
      "  def greet(name):",
      "-     print('Hi ' + name)",
      "+     print(f'Hi {name}!')",
      "      return name"
    ]
  }
}
```

Render it:

```bash
python codeshot.py shots.json -d out
# Generated: out/hello.png
```

## CLI reference

```text
usage: codeshot.py [-h] [-d OUT_DIR] [--version] json_file
```

| Argument | Default | Description |
| --- | --- | --- |
| `json_file` | required | Path to the JSON config describing the images to render |
| `-d`, `--out-dir` | `out` | Directory for generated PNGs (created if missing) |
| `-h`, `--help` | — | Show help and exit |
| `--version` | — | Print the `codeshot` version and exit |

After `pip install .`, the same command is available as `codeshot`.

## Configuration

The top-level JSON object contains an optional `_defaults` object plus one object per image.
Every other top-level key is a block name; each block generates one PNG.

```json
{
  "_defaults": { "theme": "dark", "width": 800 },
  "block_name": {
    "output": "custom-name.png",
    "title": "src/main.py",
    "language": "python",
    "code": ["  x = 1", "+ y = 2"]
  }
}
```

- **Precedence**: block options override `_defaults`, which override `Config` defaults.
- **`output`**: file name (with or without `.png`; `.png` is appended if missing). Read only from
  the block, so two images can never accidentally share a name. If omitted, the block name is used.
- **Duplicate outputs**: rejected with an error (`Two blocks use the same output`).
- **`code`**: required in every block. Accepts a string (newline-separated) or a list of lines.
  Missing `code` or unknown keys cause a clear error naming the block.

### Marking lines

Prefix **every** line of `code` with two characters:

| Prefix | Meaning | Old line no. | New line no. | Background |
| --- | --- | --- | --- | --- |
| `+ ` | Inserted line | blank | increments | green (`add`) |
| `- ` | Deleted line | increments | blank | red (`delete`) |
| `  ` | Unchanged context line | increments | increments | default |

Bare `+` and `-` lines (no trailing space) render as empty added/deleted lines. Tabs are expanded
to 4 spaces. Line numbers start at `start_line` and are tracked independently for the old and new
columns.

### Options

All `Config` fields (except `code` and `output`) may be set in `_defaults` or per block:

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `theme` | string | `"dark"` | Built-in theme: `"dark"` or `"light"` |
| `colors` | object | `{}` | Override any theme color key |
| `layout` | list | `["header", "code"]` | Blocks to draw, in order; supported: `"header"`, `"code"` |
| `title` | string | `"scan.sh"` | Text shown in the header bar |
| `language` | string | `"bash"` | Pygments lexer name; `""` disables syntax highlighting |
| `font_path` | string | `""` | Path to a monospace `.ttf` file |
| `font_size` | int | `18` | Base font size (multiplied by `scale` when drawn) |
| `line_height` | int | `28` | Vertical spacing of each code line, in pixels |
| `start_line` | int | `1` | First line number shown in the gutter |
| `line_numbers` | bool | `true` | Show old/new line-number columns |
| `signs` | bool | `true` | Show `+` / `-` markers and their gutter space |
| `radius` | int | `14` | Corner radius of the rounded frame |
| `padding` | int | `20` | Inner padding around the code, in pixels |
| `width` | int | `800` | Image width; long lines wrap to fit |
| `scale` | int | `2` | HiDPI multiplier (e.g. `2` renders 800 px as 1600 px) |

### Themes and colors

A theme provides the base palette. `colors` overrides any individual key:

| Key | Purpose | `dark` | `light` |
| --- | --- | --- | --- |
| `bg` | Image background | `#0d1117` | `#ffffff` |
| `bar` | Header bar background | `#0d1117` | `#ffffff` |
| `border` | Frame and divider border | `#3d444d` | `#d1d9e0` |
| `text` | Header text and signs | `#f0f6fc` | `#1f2328` |
| `muted` | Line numbers | `#9198a1` | `#59636e` |
| `code` | Plain code when `language` is empty | `#a5d6ff` | `#1f2328` |
| `add` | Added-line background | `#12261e` | `#dafbe1` |
| `add_num` | Added-line gutter background | `#1c4328` | `#aceebb` |
| `delete` | Deleted-line background | `#25171c` | `#ffebe9` |
| `delete_num` | Deleted-line gutter background | `#542426` | `#ffcecb` |
| `syntax` | Pygments style name | `github-dark` | `friendly` |

Example override:

```json
{
  "custom": {
    "theme": "dark",
    "colors": { "bg": "#101820", "border": "#2b3a4a", "syntax": "monokai" },
    "title": "notes.txt",
    "language": "",
    "code": "  no syntax highlighting here"
  }
}
```

Common Pygments style names include `github-dark`, `github-light`, `friendly`, `monokai`,
`dracula`, `one-dark`, `solarized-dark`, and `gruvbox-dark`.

## Python API

`codeshot` can also be imported and used directly:

```python
import codeshot

cfg = codeshot.Config(title="example.py", language="python", theme="light")
codeshot.render("  x = 1\n+ print(x)\n", cfg, "example.png")

# Batch-render from a JSON config:
created = codeshot.render_all("examples/images.json", out_dir="out")
```

Key public names:

- `Config` — dataclass holding all rendering options.
- `THEMES` — dict of built-in theme palettes; add an entry to define a new theme.
- `render(code, cfg=None, output="code.png")` — render one snippet to a PNG and return its path.
- `render_all(json_path, out_dir="out")` — render every block in a JSON file; returns created paths.
- `parse_rows(code, start)` — convert marked code into `(sign, old_no, new_no, text)` rows.
- `wrap_pieces(pieces, limit)` — wrap colored text pieces to a character limit.
- `layout_rows(rows, cfg, colors, font)` — highlight and wrap all rows.
- `Painter` — low-level drawing helper used by the `BLOCKS` render functions.

## Project layout

```text
.
├── .github/workflows/ci.yml   # GitHub Actions CI (lint, tests, example render)
├── .gitignore
├── LICENSE                    # MIT License
├── README.md
├── codeshot.py                # Main module and CLI
├── examples/
│   ├── images.json            # Example config
│   ├── rust-error-handling.png
│   └── trivy-fix.png
├── pyproject.toml             # Package metadata, console script, ruff config
├── requirements.txt           # Runtime dependencies
└── tests/
    └── test_codeshot.py       # Unit tests (stdlib unittest)
```

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt ruff

python -m unittest discover -s tests -v
ruff check .
python codeshot.py examples/images.json -d /tmp/codeshot-out
```

The CI workflow runs on pushes and pull requests to `main`/`master` across Python 3.10–3.12:
it installs dependencies, runs `ruff check .`, executes the unit tests, and verifies that both
example PNGs are generated successfully.

## Troubleshooting

- **Blurry or fallback font**: install DejaVu Sans Mono or set `CODESHOT_FONT` / `font_path` to a
  monospace `.ttf`.
- **Unknown lexer or style**: `language` must be a Pygments lexer name and `colors.syntax` a
  Pygments style name; an invalid name raises a Pygments `ClassNotFoundException`.
- **Lines wrap unexpectedly**: increase `width`, reduce `font_size`, or shorten the lines.
- **Blank gutter columns**: set `line_numbers` or `signs` to `true` (both default to `true`).

## Contributing

Issues and pull requests are welcome. Please use the bug report and feature request issue
templates, and the pull request template when opening a PR. Run the test suite and
`ruff check .` before submitting a change, and keep generated example images in sync with
`examples/images.json`.

This project follows a [Code of Conduct](CODE_OF_CONDUCT.md). To report a security problem,
please follow the [Security Policy](SECURITY.md) and use private vulnerability reporting rather
than a public issue. Release notes are drafted from `.github/RELEASE_TEMPLATE.md` and GitHub's
automatic release-notes configuration in `.github/release.yml`.

## License

Distributed under the MIT License. See [LICENSE](LICENSE) for details.
