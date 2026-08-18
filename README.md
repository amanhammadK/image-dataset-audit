# ProductLens-ViT

[![MCP](https://img.shields.io/badge/MCP-Compatible-blue)](https://modelcontextprotocol.io)
[![JavaScript](https://img.shields.io/badge/JavaScript-ES2022-yellow)](https://developer.mozilla.org/en-US/docs/Web/JavaScript)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

MCP server for e-commerce image analysis — color detection, shape classification, quality assessment, pattern detection, and product tagging.

## Features

- **Color Extraction** — Identifies dominant colors with HSL/RGB/Hex values and percentages
- **Color Harmony Analysis** — Detects complementary, analogous, triadic, and split-complementary palettes
- **Shape Detection** — Classifies shapes (circle, rectangle, triangle, ellipse, irregular) using edge detection
- **Quality Assessment** — Scores images on blur, noise, exposure, and composition
- **Pattern Detection** — Identifies stripes, dots, and mixed patterns
- **Composition Analysis** — Rule of thirds, symmetry, and visual balance scoring
- **Product Tagging** — Auto-generates tags from image metadata and pixel analysis
- **Similarity Search** — Finds similar products using cosine similarity on feature vectors
- **Attribute Detection** — Extracts color, pattern, tone, saturation, and text presence

## Tools

| Tool | Description |
|------|-------------|
| `analyze_image` | Full image analysis (colors, shapes, quality, patterns, composition) |
| `generate_tags` | Generate product tags from name/URL/metadata |
| `extract_colors` | Extract dominant colors from pixel data |
| `assess_quality` | Assess image quality (blur, noise, exposure, composition) |
| `detect_shapes` | Detect and classify shapes in pixel data |

## Installation

```bash
npm install productlens-vit
```

### From Source

```bash
git clone https://github.com/your-org/productlens-vit.git
cd productlens-vit
npm install
```

## Usage

### MCP Server Configuration

```json
{
  "mcpServers": {
    "productlens": {
      "command": "node",
      "args": ["path/to/productlens-vit/src/index.js"]
    }
  }
}
```

### Analyze Image

```typescript
const result = await client.callTool({
  name: "analyze_image",
  arguments: {
    pixels: [[255, 0, 0], [0, 255, 0], [0, 0, 255], ...],
    width: 800,
    height: 600
  }
});

// Returns comprehensive analysis including colors, shapes, quality, composition
```

### Generate Product Tags

```typescript
const result = await client.callTool({
  name: "generate_tags",
  arguments: {
    name: "Blue Wireless Bluetooth Headphones",
    url: "https://store.com/products/blue-headphones",
    category: "Electronics"
  }
});

// Returns:
// {
//   "tags": [
//     { "tag": "electronics", "confidence": 0.92 },
//     { "tag": "audio", "confidence": 0.88 },
//     { "tag": "blue", "confidence": 0.85 },
//     { "tag": "headphones", "confidence": 0.82 },
//     { "tag": "wireless", "confidence": 0.78 }
//   ]
// }
```

### Extract Colors

```typescript
const result = await client.callTool({
  name: "extract_colors",
  arguments: {
    pixels: [[200, 50, 50], [50, 200, 50], [50, 50, 200], ...]
  }
});

// Returns dominant colors with RGB, HSL, Hex, and percentage
```

### Assess Quality

```typescript
const result = await client.callTool({
  name: "assess_quality",
  arguments: {
    pixels: [...],
    width: 1920,
    height: 1080
  }
});

// Returns score (0-100), blur detection, noise level, exposure, resolution
```

## Architecture

```
┌─────────────────────────────────────────────┐
│             MCP Client (IDE/Agent)          │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│          ProductLens MCP Server             │
│  ┌─────────────┐  ┌──────────────────────┐  │
│  │analyze_image │  │   generate_tags      │  │
│  └──────┬──────┘  └──────────┬───────────┘  │
│         │                    │              │
│         ▼                    ▼              │
│  ┌──────────────────────────────────────┐   │
│  │         Analysis Engine              │   │
│  │  ┌──────────┐ ┌───────────────────┐  │   │
│  │  │  Color   │ │  Shape            │  │   │
│  │  │ Extractor│ │  Classifier       │  │   │
│  │  └──────────┘ └───────────────────┘  │   │
│  │  ┌──────────┐ ┌───────────────────┐  │   │
│  │  │ Quality  │ │  Pattern          │  │   │
│  │  │ Assessor │ │  Detector         │  │   │
│  │  └──────────┘ └───────────────────┘  │   │
│  │  ┌──────────┐ ┌───────────────────┐  │   │
│  │  │Product   │ │  Similarity       │  │   │
│  │  │Tagger    │ │  Search           │  │   │
│  │  └──────────┘ └───────────────────┘  │   │
│  └──────────────────────────────────────┘   │
│  ┌──────────────────────────────────────┐   │
│  │       Computer Vision Pipeline       │   │
│  │  • RGB → HSL conversion              │   │
│  │  • Sobel edge detection              │   │
│  │  • Laplacian blur detection          │   │
│  │  • Contour finding                   │   │
│  │  • Rule of thirds analysis           │   │
│  └──────────────────────────────────────┘   │
└─────────────────────────────────────────────┘
```

## Color Detection

### Supported Colors

| Color | H Range | S Range | L Range |
|-------|---------|---------|---------|
| Red | 340-20° | 40-100 | 20-80 |
| Orange | 20-45° | 40-100 | 30-80 |
| Yellow | 45-70° | 40-100 | 40-85 |
| Green | 70-170° | 25-100 | 20-70 |
| Blue | 190-260° | 30-100 | 20-75 |
| Purple | 260-310° | 20-100 | 20-70 |
| Pink | 310-340° | 30-100 | 50-90 |
| White | 0-360° | 0-10 | 85-100 |
| Black | 0-360° | 0-10 | 0-15 |
| Gray | 0-360° | 0-15 | 20-80 |

### Color Harmony Rules

| Harmony | Angle | Tolerance |
|---------|-------|-----------|
| Complementary | 180° | ±30° |
| Analogous | 30° | ±15° |
| Triadic | 120° | ±20° |
| Split-Complementary | 150° | ±25° |
| Tetradic | 90° | ±20° |

## Shape Detection

### Algorithm

1. **Edge Detection** — Sobel operator computes gradient magnitude
2. **Contour Finding** — Traces connected edge pixels
3. **Shape Classification** — Analyzes circularity, aspect ratio, and corner count

### Shape Classification

| Shape | Criteria |
|-------|----------|
| Circle | Circularity > 0.85 |
| Ellipse | Circularity > 0.6 |
| Triangle | 3 corners detected |
| Rectangle | 4 corners, aspect ratio ≠ 1 |
| Square | 4 corners, aspect ratio ≈ 1 |
| Line | Aspect ratio > 2.5 |
| Irregular | No clear pattern |

## Quality Assessment

### Scoring System

| Factor | Sharp | Acceptable | Blurry | Blurry |
|--------|-------|------------|--------|--------|
| Laplacian Variance | >500 | >100 | >30 | <30 |

| Factor | Clean | Low Noise | Moderate | Noisy |
|--------|-------|-----------|----------|-------|
| Neighbor Diff | <3 | <8 | <15 | >15 |

### Quality Score

```
score = 100
score -= (blur penalty: 0-30)
score -= (noise penalty: 0-25)
score -= (exposure penalty: 0-20)
```

## Product Categories

| Category | Keywords |
|----------|----------|
| Electronics | phone, laptop, tablet, headphone, speaker, camera |
| Clothing | shirt, pants, dress, jacket, shoe, hat |
| Home | furniture, lamp, rug, pillow, shelf, table |
| Sports | ball, racket, bat, glove, helmet, bike |
| Books | book, novel, textbook, journal, magazine |
| Food | snack, drink, bottle, can, package |
| Toys | toy, game, puzzle, figure, lego |
| Automotive | car, truck, tire, wheel, engine |
| Beauty | makeup, lipstick, cream, lotion, perfume |

## Testing

```bash
npm test
```

## License

MIT
