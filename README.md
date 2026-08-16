# ProductLens ViT

Image analysis for e-commerce — color detection, shape classification, quality assessment, pattern detection, and product tagging.

## Features

- **5 tools** — analyze_image, generate_tags, extract_colors, assess_quality, detect_shapes
- **Color detection** — dominant colors, color harmony, palette generation
- **Shape classification** — round, rectangular, cylindrical, triangular, irregular
- **Quality assessment** — blur, noise, exposure, composition analysis
- **Pattern detection** — stripes, dots, grid, checkerboard
- **Product tagging** — automatic tags from name, URL, or metadata

## Install

```bash
npm install
```

## Usage

### With Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "productlens": {
      "command": "node",
      "args": ["/path/to/productlens-vit/src/index.js"]
    }
  }
}
```

## Tools

| Tool | Description |
|------|-------------|
| `analyze_image` | Full image analysis (colors, shapes, quality, patterns) |
| `generate_tags` | Generate product tags from name/URL/metadata |
| `extract_colors` | Extract dominant colors from pixel data |
| `assess_quality` | Assess image quality metrics |
| `detect_shapes` | Detect and classify shapes |

## License

MIT
