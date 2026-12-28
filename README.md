# 📸 codeshot

[![CI](https://github.com/Alomgir-Bhuiyan/codeshot/actions/workflows/ci.yml/badge.svg)](https://github.com/Alomgir-Bhuiyan/codeshot/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-green.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Render syntax-highlighted code and diff snapshots to polished PNG images from a simple JSON config.

`codeshot` turns marked code snippets into shareable, high-resolution images: ideal for READMEs,
documentation, blog posts, release notes, pull-request summaries, and social posts. It is built on
[Pillow](https://python-pillow.org/) and [Pygments](https://pygments.org/), with no web service or
browser required.

## 📑 Table of contents

- [Features](#-features)
- [Examples](#️-examples)
- [Installation](#-installation)
- [Quick start](#-quick-start)
- [CLI reference](#-cli-reference)
- [Configuration](#️-configuration)
- [Python API](#-python-api)
- [How it works](#-how-it-works)
- [Extending](#-extending)
- [Project layout](#-project-layout)
- [Development](#-development)
- [Troubleshooting](#-troubleshooting)
- [Limitations](#️-limitations)
- [Contributing](#-contributing)
- [License](#-license)

## ✨ Features

- **Diff aware**: `+` / `-` / unchanged line markers, tinted line backgrounds, and dual old/new
  line-number gutters.
- **Word-level highlight**: the changed part of a line gets a stronger, rounded highlight.
- **Syntax highlighting**: any [Pygments lexer](https://pygments.org/docs/lexers/) (`python`,
  `rust`, `bash`, `go`, ...) paired with a Pygments style.
- **Two built-in themes** (`dark`, `light`) with per-color overrides and custom theme support.
- **Automatic wrapping**: long lines wrap to the image width, keeping syntax colors and line numbers.
- **GitHub-style header**: file path, change counters, and decorative buttons.
- **Polished output**: rounded corners, subtle border, and high-DPI (`scale`) rendering.
- **Batch rendering**: one JSON file can describe any number of images, sharing options via
  `_defaults`.
- **Portable**: runs on Linux, macOS, Windows, and Termux; works as a CLI or a Python library.

## 🖼️ Examples

Trivy workflow diff (`examples/trivy-fix.png`, generated from `examples/images.json`):

![Trivy workflow diff](examples/trivy-fix.png)

Rust error handling diff (`examples/rust-error-handling.png`):

![Rust error handling diff](examples/rust-error-handling.png)

## 📦 Installation

Requires **Python 3.9+**.

### From source

```bash
git clone https://github.com/Alomgir-Bhuiyan/codeshot.git
cd codeshot
pip install -r requirements.txt
python codeshot.py examples/images.json -d out
```

On Termux, install Pillow from the package manager first: `pkg install python python-pillow`.

### Install as a package (optional)

```bash
pip install .
codeshot examples/images.json -d out
```

For development, use `pip install -e .`.

## 🚀 Quick start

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

## 💻 CLI reference

```text
usage: codeshot [-h] [-d OUT_DIR] [--version] json_file
```

| Argument | Default | Description |
| --- | --- | --- |
| `json_file` | required | JSON config describing the images to render |
| `-d`, `--out-dir` | `out` | Directory for generated PNGs (created if missing) |
| `-h`, `--help` | — | Show help and exit |
| `--version` | — | Print the version and exit |

## ⚙️ Configuration

The top-level JSON object contains an optional `_defaults` object plus one object per image.
Every other top-level key is a block name; each block generates one PNG. A JSON **list of config
objects** is also accepted (each object can carry its own `_defaults`), which is the format used
by `examples/images.json`.

- **Precedence**: block options override `_defaults`, which override `Config` defaults.
- **`output`**: file name; `.png` is appended if missing. Read only from the block, so
  `_defaults` cannot give every image the same name. If omitted, the block name is used.
- **Duplicate outputs**: rejected with an error (`Two blocks use the same output`).
- **`code`**: required in every block. A newline-separated string or a list of lines.
  Missing `code` or unknown keys cause an error naming the block.

### Marking lines

Prefix **every** line of `code` with two characters:

| Prefix | Meaning | Old line no. | New line no. | Background |
| --- | --- | --- | --- | --- |
| `+ ` | Inserted line | blank | increments | green (`add`) |
| `- ` | Deleted line | increments | blank | red (`delete`) |
| two spaces | Unchanged line | increments | increments | default |

Bare `+` and `-` lines render as empty added/deleted lines. Tabs are expanded to 4 spaces.
Inside JSON, write `"` as `\"` and `\` as `\\`.

### Options

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `theme` | string | `"dark"` | `"dark"` or `"light"` |
| `colors` | object | `{}` | Override any theme color key |
| `layout` | list | `["header", "code"]` | Parts to draw, in order |
| `title` | string | `"scan.sh"` | File path shown in the header |
| `language` | string | `"bash"` | Pygments lexer name; `""` disables highlighting |
| `buttons` | list | `["view", "menu"]` | Decorative header buttons |
| `word_diff` | bool | `true` | Highlight changed words |
| `word_radius` | int | `4` | Corner radius of the word highlight |
| `font_path` | string | `""` | Path to a monospace `.ttf` file |
| `font_size` | int | `18` | Code font size (multiplied by `scale`) |
| `line_height` | int | `28` | Height of each code line |
| `start_line` | int | `1` | First line number |
| `line_numbers` | bool | `true` | Show old/new line-number columns |
| `signs` | bool | `true` | Show `+` / `-` markers |
| `radius` | int | `14` | Corner radius of the frame |
| `padding` | int | `20` | Inner padding |
| `width` | int | `800` | Logical width; long lines wrap to fit |
| `scale` | int | `2` | HiDPI multiplier (800 renders as 1600 px) |

If you increase `font_size`, increase `line_height` too.

### Themes and colors

| Key | Purpose | `dark` | `light` |
| --- | --- | --- | --- |
| `bg` | Image background | `#0d1117` | `#ffffff` |
| `bar` | Header background | `#151b23` | `#f6f8fa` |
| `border` | Frame and divider | `#3d444d` | `#d1d9e0` |
| `text` | Header text and signs | `#f0f6fc` | `#1f2328` |
| `muted` | Line numbers and icons | `#9198a1` | `#59636e` |
| `code` | Plain code when `language` is empty | `#a5d6ff` | `#1f2328` |
| `add` | Added-line background | `#12261e` | `#dafbe1` |
| `add_num` | Added-line gutter | `#1c4328` | `#aceebb` |
| `add_word` | Changed words in added lines | `#1f572d` | `#abf2bc` |
| `delete` | Deleted-line background | `#25171c` | `#ffebe9` |
| `delete_num` | Deleted-line gutter | `#542426` | `#ffcecb` |
| `delete_word` | Changed words in deleted lines | `#7d2f2f` | `#ffc1bc` |
| `syntax` | Pygments style name | `github-dark` | `friendly` |

```json
{
  "custom": {
    "colors": { "bg": "#101820", "border": "#2b3a4a", "syntax": "monokai" },
    "title": "notes.txt",
    "language": "",
    "code": "  no syntax highlighting here"
  }
}
```

### Fonts

The code font is chosen in this order:

1. `font_path` in the config
2. The `CODESHOT_FONT` environment variable
3. Droid Sans Mono, Liberation Mono, or DejaVu Sans Mono from common font folders
4. Pillow's built-in font (not monospace, so alignment may be off)

```bash
CODESHOT_FONT=/path/to/JetBrainsMono-Regular.ttf codeshot examples/images.json -d out
```

## 🐍 Python API

```python
import codeshot

cfg = codeshot.Config(title="example.py", language="python", theme="light")
codeshot.render("  x = 1\n+ print(x)\n", cfg, "example.png")

# Batch-render from a JSON config
created = codeshot.render_all("examples/images.json", out_dir="out")
```

| Name | Description |
| --- | --- |
| `Config` | Dataclass holding all rendering options |
| `THEMES` | Built-in palettes; add an entry to define a theme |
| `render(code, cfg=None, output="code.png")` | Render one snippet and return its path |
| `render_all(json_path, out_dir="out")` | Render every block; returns the created paths |
| `parse_rows(code, start)` | Marked code to `(sign, old_no, new_no, text)` rows |
| `changed_ranges(rows)` | Find the changed character ranges |
| `wrap_pieces(pieces, limit)` | Wrap colored pieces to a character limit |
| `layout_rows(rows, cfg, colors, font)` | Highlight and wrap all rows |
| `Painter` | Low-level drawing helper used by `BLOCKS` |

## 🧠 How it works

```mermaid
flowchart LR
    A[JSON block] --> B[parse_rows]
    B --> C[changed_ranges]
    C --> D[colorize and wrap]
    D --> E[header and code blocks]
    E --> F[PNG]
```

## 🧩 Extending

Each entry in `BLOCKS` is a pair: a height function and a draw function.
Add this to `codeshot.py` after `BLOCKS`:

```python
def note_height(cfg, rows):
    return 40

def draw_note(p, y, rows):
    # Simple note under the code
    p.text(p.cfg.padding, y + 20, "Proposed change", p.c["muted"])

BLOCKS["note"] = (note_height, draw_note)
```

Then use `"layout": ["header", "code", "note"]`.

## 🗂️ Project layout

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

## 🔧 Development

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
example PNGs are generated.

## 🛠️ Troubleshooting

| Problem | Fix |
| --- | --- |
| Blurry or misaligned text | Set `font_path` or `CODESHOT_FONT` to a monospace `.ttf` |
| `ClassNotFound` error | Check the `language` and `colors.syntax` names |
| Lines wrap unexpectedly | Increase `width` or reduce `font_size` |
| `has unknown keys` | Check the spelling against the options table |
| `JSONDecodeError` | Look for a missing comma or an unescaped quote |

## ⚠️ Limitations

- Highlighting works line by line, so multi-line strings and comments may be colored incorrectly.
- Wrapping is by character count and can split a word.
- Wide characters (such as Bangla or emoji) may not align or render.
- Word highlighting pairs deleted and inserted lines by their order.

## 🤝 Contributing

Issues and pull requests are welcome. Please use the bug report and feature request issue
templates, and the pull request template when opening a PR. Run the test suite and
`ruff check .` before submitting, and keep example images in sync with `examples/images.json`.

This project follows a [Code of Conduct](CODE_OF_CONDUCT.md). To report a security problem,
follow the [Security Policy](SECURITY.md) and use private vulnerability reporting rather than a
public issue. Release notes are drafted from `.github/RELEASE_TEMPLATE.md` and GitHub's
automatic release-notes configuration in `.github/release.yml`.

## 📄 License

Distributed under the MIT License. See [LICENSE](LICENSE) for details.
