<p align="center">
  <img src="assets/prettyjson.svg" alt="PrettyJSON" width="128" height="128">
</p>

<h1 align="center">PrettyJSON</h1>

<p align="center">
  A beautiful desktop JSON validator and formatter with syntax highlighting.
</p>

---

## Features

- **Validate JSON** - Instantly check if your JSON is valid with detailed error messages
- **Auto-format** - Pretty-print JSON with proper indentation
- **Minify** - Compress JSON to a single line
- **Syntax Highlighting** - Different colors for keys, strings, numbers, booleans, and brackets
- **Error Highlighting** - Visual indicator showing exactly where the error is located
- **Line Numbers** - Easy navigation through large JSON files
- **Dark/Light Mode** - Automatically follows your system theme
- **Copy to Clipboard** - One-click copy of formatted JSON

## Installation

### Requirements

- Python 3.9+
- PyQt6

### Install dependencies

```bash
pip install PyQt6
```

### Run the application

```bash
python prettyjson.py
```

### Desktop Integration (Linux)

To add PrettyJSON to your application menu:

```bash
cp prettyjson.desktop ~/.local/share/applications/
update-desktop-database ~/.local/share/applications/
```

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+Enter` | Validate & Format |
| `Ctrl+M` | Minify |
| `Ctrl+O` | Open file |
| `Ctrl+Shift+S` | Save as |
| `Ctrl+Q` | Quit |

## License

MIT License
