const COLOR_RANGES = {
  red:    { hMin: 340, hMax: 20, sMin: 40, lMin: 20, lMax: 80 },
  orange: { hMin: 20, hMax: 45, sMin: 40, lMin: 30, lMax: 80 },
  yellow: { hMin: 45, hMax: 70, sMin: 40, lMin: 40, lMax: 85 },
  green:  { hMin: 70, hMax: 170, sMin: 25, lMin: 20, lMax: 70 },
  blue:   { hMin: 190, hMax: 260, sMin: 30, lMin: 20, lMax: 75 },
  purple: { hMin: 260, hMax: 310, sMin: 20, lMin: 20, lMax: 70 },
  pink:   { hMin: 310, hMax: 340, sMin: 30, lMin: 50, lMax: 90 },
  white:  { hMin: 0, hMax: 360, sMin: 0, sMax: 10, lMin: 85, lMax: 100 },
  black:  { hMin: 0, hMax: 360, sMin: 0, sMax: 10, lMin: 0, lMax: 15 },
  gray:   { hMin: 0, hMax: 360, sMin: 0, sMax: 15, lMin: 20, lMax: 80 },
};

const SHAPE_KEYWORDS = {
  round: ['ball', 'circle', 'sphere', 'orb', 'globe', 'wheel', 'button', 'dot', 'ring'],
  rectangular: ['box', 'block', 'brick', 'slab', 'panel', 'board', 'frame', 'tablet', 'phone', 'laptop', 'monitor', 'book', 'shelf', 'drawer'],
  cylindrical: ['bottle', 'can', 'tube', 'pipe', 'column', 'drum', 'mug', 'cup', 'glass', 'vase'],
  irregular: ['organic', 'abstract', 'natural', 'irregular', 'blob', 'amorphous'],
  triangular: ['cone', 'pyramid', 'wedge', 'prism', 'triangle'],
};

const MATERIAL_KEYWORDS = {
  plastic: ['case', 'cover', 'holder', 'container', 'toy', 'bottle', 'cap'],
  metal: ['tool', 'utensil', 'hardware', 'instrument', 'wire', 'chain', 'lock', 'key'],
  fabric: ['cloth', 'textile', 'garment', 'bag', 'pouch', 'wrap', 'towel'],
  wood: ['furniture', 'table', 'chair', 'shelf', 'cabinet', 'box', 'crate'],
  glass: ['window', 'lens', 'screen', 'mirror', 'vase', 'cup'],
  leather: ['shoe', 'boot', 'bag', 'wallet', 'belt', 'jacket', 'purse'],
};

const CATEGORY_RULES = [
  { category: 'Electronics', keywords: ['phone', 'laptop', 'computer', 'tablet', 'headphone', 'speaker', 'camera', 'watch', 'charger', 'cable', 'keyboard', 'mouse', 'monitor', 'display', 'router', 'drive', 'ssd', 'gpu', 'cpu'] },
  { category: 'Clothing', keywords: ['shirt', 'pants', 'dress', 'jacket', 'coat', 'shoe', 'boot', 'hat', 'scarf', 'sock', 'underwear', 'sweater', 'hoodie', 'jeans', 'shorts', 'suit', 'tie'] },
  { category: 'Home', keywords: ['furniture', 'lamp', 'rug', 'curtain', 'pillow', 'blanket', 'towel', 'shelf', 'table', 'chair', 'sofa', 'bed', 'mirror', 'vase', 'candle'] },
  { category: 'Sports', keywords: ['ball', 'racket', 'bat', 'club', 'glove', 'helmet', 'mat', 'weights', 'dumbbell', 'bike', 'skate', 'surf', 'yoga', 'fitness'] },
  { category: 'Books', keywords: ['book', 'novel', 'textbook', 'journal', 'magazine', 'comic', 'manual', 'guide', 'atlas'] },
  { category: 'Food', keywords: ['snack', 'drink', 'bottle', 'can', 'package', 'box', 'bag', 'jar', 'container', 'food', 'meal'] },
  { category: 'Toys', keywords: ['toy', 'game', 'puzzle', 'figure', 'doll', 'lego', 'block', 'plush', 'stuffed'] },
  { category: 'Automotive', keywords: ['car', 'truck', 'tire', 'wheel', 'engine', 'oil', 'filter', 'brake', 'battery', 'wiper'] },
  { category: 'Beauty', keywords: ['makeup', 'lipstick', 'mascara', 'cream', 'lotion', 'perfume', 'brush', 'sponge', 'serum'] },
];

const USAGE_HINTS = {
  Footwear: ['walking', 'sports', 'casual wear'],
  Apparel: ['clothing', 'fashion', 'wearable'],
  Computers: ['productivity', 'gaming', 'work'],
  'Mobile Devices': ['communication', 'portable', 'smart'],
  Audio: ['listening', 'entertainment', 'wireless'],
  Peripherals: ['input device', 'accessory', 'desktop'],
  Bags: ['carrying', 'storage', 'travel'],
  Watches: ['timekeeping', 'accessory', 'wearable'],
  Drinkware: ['beverage', 'kitchen', 'dining'],
  Furniture: ['seating', 'workspace', 'home'],
  Leather: ['footwear', 'accessory', 'premium'],
};

const COLOR_HARMONY_RULES = {
  complementary: { angle: 180, tolerance: 30 },
  analogous: { angle: 30, tolerance: 15 },
  triadic: { angle: 120, tolerance: 20 },
  splitComplementary: { angle: 150, tolerance: 25 },
  tetradic: { angle: 90, tolerance: 20 },
};

const PATTERN_DETECTION = {
  stripes: { minWidth: 2, maxWidth: 20, varianceThreshold: 0.3 },
  dots: { minRadius: 2, maxRadius: 15, densityThreshold: 0.1 },
  grid: { cellSize: 10, alignmentTolerance: 5 },
  checkerboard: { cellSize: 8, contrastThreshold: 40 },
};

function rgbToHsl(r, g, b) {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  let h, s;
  const l = (max + min) / 2;

  if (max === min) {
    h = s = 0;
  } else {
    const d = max - min;
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
    switch (max) {
      case r: h = ((g - b) / d + (g < b ? 6 : 0)) / 6; break;
      case g: h = ((b - r) / d + 2) / 6; break;
      case b: h = ((r - g) / d + 4) / 6; break;
    }
  }
  return { h: Math.round(h * 360), s: Math.round(s * 100), l: Math.round(l * 100) };
}

function hslToRgb(h, s, l) {
  h /= 360; s /= 100; l /= 100;
  let r, g, b;
  if (s === 0) {
    r = g = b = l;
  } else {
    const hue2rgb = (p, q, t) => {
      if (t < 0) t += 1;
      if (t > 1) t -= 1;
      if (t < 1 / 6) return p + (q - p) * 6 * t;
      if (t < 1 / 2) return q;
      if (t < 2 / 3) return p + (q - p) * (2 / 3 - t) * 6;
      return p;
    };
    const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
    const p = 2 * l - q;
    r = hue2rgb(p, q, h + 1 / 3);
    g = hue2rgb(p, q, h);
    b = hue2rgb(p, q, h - 1 / 3);
  }
  return { r: Math.round(r * 255), g: Math.round(g * 255), b: Math.round(b * 255) };
}

function classifyColor(h, s, l) {
  for (const [name, range] of Object.entries(COLOR_RANGES)) {
    let hMatch = false;
    if (range.hMin <= range.hMax) {
      hMatch = h >= range.hMin && h <= range.hMax;
    } else {
      hMatch = h >= range.hMin || h <= range.hMax;
    }
    const sMatch = s >= range.sMin && (!range.sMax || s <= range.sMax);
    const lMatch = l >= range.lMin && l <= range.lMax;
    if (hMatch && sMatch && lMatch) return name;
  }
  return 'unknown';
}

function extractDominantColors(pixels, numColors = 5) {
  if (!pixels || pixels.length === 0) return [];

  const colorBuckets = new Map();
  const step = Math.max(1, Math.floor(pixels.length / 1000));

  for (let i = 0; i < pixels.length; i += step) {
    const pixel = pixels[i];
    const r = (pixel >> 16) & 0xff;
    const g = (pixel >> 8) & 0xff;
    const b = pixel & 0xff;
    const quantizedR = Math.round(r / 8) * 8;
    const quantizedG = Math.round(g / 8) * 8;
    const quantizedB = Math.round(b / 8) * 8;
    const key = `${quantizedR},${quantizedG},${quantizedB}`;
    if (!colorBuckets.has(key)) {
      colorBuckets.set(key, { r: quantizedR, g: quantizedG, b: quantizedB, count: 0, totalR: 0, totalG: 0, totalB: 0 });
    }
    const bucket = colorBuckets.get(key);
    bucket.count++;
    bucket.totalR += r;
    bucket.totalG += g;
    bucket.totalB += b;
  }

  const sortedBuckets = [...colorBuckets.values()].sort((a, b) => b.count - a.count);

  const dominantColors = [];
  const totalSampled = Math.floor(pixels.length / step);

  for (const bucket of sortedBuckets.slice(0, numColors * 3)) {
    const avgR = Math.round(bucket.totalR / bucket.count);
    const avgG = Math.round(bucket.totalG / bucket.count);
    const avgB = Math.round(bucket.totalB / bucket.count);
    const hsl = rgbToHsl(avgR, avgG, avgB);
    const name = classifyColor(hsl.h, hsl.s, hsl.l);
    const percentage = (bucket.count / totalSampled) * 100;

    let isDuplicate = false;
    for (const existing of dominantColors) {
      const dr = existing.rgb.r - avgR;
      const dg = existing.rgb.g - avgG;
      const db = existing.rgb.b - avgB;
      if (Math.sqrt(dr * dr + dg * dg + db * db) < 30) {
        existing.percentage += percentage;
        isDuplicate = true;
        break;
      }
    }

    if (!isDuplicate) {
      dominantColors.push({
        name,
        rgb: { r: avgR, g: avgG, b: avgB },
        hsl,
        hex: `#${avgR.toString(16).padStart(2, '0')}${avgG.toString(16).padStart(2, '0')}${avgB.toString(16).padStart(2, '0')}`,
        percentage: Math.round(percentage * 10) / 10,
      });
    }
  }

  return dominantColors.slice(0, numColors);
}

function analyzeColorHarmony(colors) {
  if (colors.length < 2) return { type: 'monochromatic', score: 1.0, description: 'Single dominant color' };

  const hues = colors.filter(c => c.hsl.s > 15).map(c => c.hsl.h);
  if (hues.length < 2) return { type: 'monochromatic', score: 0.9, description: 'Low saturation - monochromatic palette' };

  const harmonies = [];
  for (let i = 0; i < hues.length; i++) {
    for (let j = i + 1; j < hues.length; j++) {
      const diff = Math.abs(hues[i] - hues[j]);
      const angle = Math.min(diff, 360 - diff);
      for (const [name, rule] of Object.entries(COLOR_HARMONY_RULES)) {
        if (Math.abs(angle - rule.angle) <= rule.tolerance) {
          harmonies.push({ type: name, angle, hue1: hues[i], hue2: hues[j] });
        }
      }
    }
  }

  if (harmonies.length > 0) {
    const best = harmonies[0];
    const score = 1 - (Math.abs(best.angle - COLOR_HARMONY_RULES[best.type].angle) / COLOR_HARMONY_RULES[best.type].tolerance);
    return {
      type: best.type,
      score: Math.round(Math.max(0.5, score) * 100) / 100,
      description: `Colors approximately ${Math.round(best.angle)}° apart - ${best.type} harmony`,
    };
  }

  return { type: 'discordant', score: 0.3, description: 'No clear color harmony detected' };
}

function generatePalette(dominantColors) {
  return dominantColors.map(color => ({
    primary: color,
    lighter: (() => {
      const lighter = hslToRgb(color.hsl.h, color.hsl.s, Math.min(95, color.hsl.l + 20));
      return { ...lighter, hex: `#${lighter.r.toString(16).padStart(2, '0')}${lighter.g.toString(16).padStart(2, '0')}${lighter.b.toString(16).padStart(2, '0')}` };
    })(),
    darker: (() => {
      const darker = hslToRgb(color.hsl.h, color.hsl.s, Math.max(5, color.hsl.l - 20));
      return { ...darker, hex: `#${darker.r.toString(16).padStart(2, '0')}${darker.g.toString(16).padStart(2, '0')}${darker.b.toString(16).padStart(2, '0')}` };
    })(),
    muted: (() => {
      const muted = hslToRgb(color.hsl.h, Math.max(5, color.hsl.s - 30), color.hsl.l);
      return { ...muted, hex: `#${muted.r.toString(16).padStart(2, '0')}${muted.g.toString(16).padStart(2, '0')}${muted.b.toString(16).padStart(2, '0')}` };
    })(),
  }));
}

function computeEdgeMap(width, height, pixels) {
  const edges = new Float32Array(width * height);
  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      const idx = y * width + x;
      const getGray = (px, py) => {
        const p = pixels[py * width + px];
        return ((p >> 16) & 0xff) * 0.299 + ((p >> 8) & 0xff) * 0.587 + (p & 0xff) * 0.114;
      };
      const gx = -getGray(x - 1, y - 1) + getGray(x + 1, y - 1)
                 - 2 * getGray(x - 1, y) + 2 * getGray(x + 1, y)
                 - getGray(x - 1, y + 1) + getGray(x + 1, y + 1);
      const gy = -getGray(x - 1, y - 1) - 2 * getGray(x, y - 1) - getGray(x + 1, y - 1)
                 + getGray(x - 1, y + 1) + 2 * getGray(x, y + 1) + getGray(x + 1, y + 1);
      edges[idx] = Math.sqrt(gx * gx + gy * gy);
    }
  }
  return edges;
}

function findContours(edges, width, height, threshold = 50) {
  const visited = new Uint8Array(width * height);
  const contours = [];

  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      const idx = y * width + x;
      if (edges[idx] > threshold && !visited[idx]) {
        const contour = [];
        let cx = x, cy = y;
        const dirs = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]];

        while (cx >= 0 && cx < width && cy >= 0 && cy < height) {
          const ci = cy * width + cx;
          if (visited[ci] || edges[ci] <= threshold) break;
          visited[ci] = 1;
          contour.push({ x: cx, y: cy });
          let found = false;
          for (const [dx, dy] of dirs) {
            const nx = cx + dx, ny = cy + dy;
            if (nx >= 0 && nx < width && ny >= 0 && ny < height) {
              const ni = ny * width + nx;
              if (edges[ni] > threshold && !visited[ni]) {
                cx = nx; cy = ny;
                found = true;
                break;
              }
            }
          }
          if (!found) break;
        }

        if (contour.length >= 10) {
          contours.push(contour);
        }
      }
    }
  }
  return contours;
}

function classifyShape(contour) {
  if (contour.length < 10) return { shape: 'unknown', confidence: 0 };

  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  let cx = 0, cy = 0;
  for (const p of contour) {
    minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
    minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
    cx += p.x; cy += p.y;
  }
  cx /= contour.length;
  cy /= contour.length;

  const width = maxX - minX;
  const height = maxY - minY;
  const aspectRatio = width / Math.max(height, 1);
  const area = width * height;
  const contourArea = contour.length;

  const distances = contour.map(p => Math.sqrt((p.x - cx) ** 2 + (p.y - cy) ** 2));
  const avgRadius = distances.reduce((a, b) => a + b, 0) / distances.length;
  const radiusVariance = distances.reduce((sum, d) => sum + (d - avgRadius) ** 2, 0) / distances.length;
  const radiusStdDev = Math.sqrt(radiusVariance);
  const circularity = 1 - (radiusStdDev / avgRadius);

  if (circularity > 0.85) {
    return { shape: 'circle', confidence: Math.min(0.95, circularity), center: { x: cx, y: cy }, radius: avgRadius };
  }

  const corners = [];
  for (let i = 2; i < contour.length - 2; i++) {
    const prev = contour[i - 2];
    const curr = contour[i];
    const next = contour[i + 2];
    const angle = Math.abs(
      Math.atan2(next.y - curr.y, next.x - curr.x) -
      Math.atan2(prev.y - curr.y, prev.x - curr.x)
    );
    if (angle > Math.PI * 0.7) {
      corners.push(curr);
    }
  }

  if (corners.length >= 3 && corners.length <= 5) {
    if (corners.length === 3) {
      return { shape: 'triangle', confidence: 0.8, corners, center: { x: cx, y: cy } };
    }
    if (corners.length === 4) {
      if (Math.abs(aspectRatio - 1) < 0.15) {
        return { shape: 'square', confidence: 0.75, corners, center: { x: cx, y: cy } };
      }
      return { shape: 'rectangle', confidence: 0.8, corners, aspectRatio, center: { x: cx, y: cy } };
    }
  }

  if (aspectRatio > 2.5) {
    return { shape: 'line', confidence: 0.7, aspectRatio, center: { x: cx, y: cy } };
  }

  if (circularity > 0.6) {
    return { shape: 'ellipse', confidence: 0.65, aspectRatio, center: { x: cx, y: cy } };
  }

  return { shape: 'irregular', confidence: 0.5, center: { x: cx, y: cy } };
}

function detectShapes(edges, width, height) {
  const contours = findContours(edges, width, height);
  const shapes = contours.map(c => classifyShape(c));
  const shapeCounts = {};
  for (const s of shapes) {
    shapeCounts[s.shape] = (shapeCounts[s.shape] || 0) + 1;
  }
  return {
    shapes,
    shapeCounts,
    primaryShape: Object.entries(shapeCounts).sort((a, b) => b[1] - a[1])[0]?.[0] || 'unknown',
    contourCount: contours.length,
  };
}

function computeLaplacian(width, height, pixels) {
  const laplacian = new Float32Array(width * height);
  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      const idx = y * width + x;
      const getGray = (px, py) => {
        const p = pixels[py * width + px];
        return ((p >> 16) & 0xff) * 0.299 + ((p >> 8) & 0xff) * 0.587 + (p & 0xff) * 0.114;
      };
      laplacian[idx] = -4 * getGray(x, y) + getGray(x - 1, y) + getGray(x + 1, y)
                       + getGray(x, y - 1) + getGray(x, y + 1);
    }
  }
  return laplacian;
}

function detectBlur(laplacian) {
  let sum = 0;
  let sumSq = 0;
  const n = laplacian.length;
  for (let i = 0; i < n; i++) {
    sum += laplacian[i];
    sumSq += laplacian[i] * laplacian[i];
  }
  const mean = sum / n;
  const variance = sumSq / n - mean * mean;
  let quality;
  if (variance > 500) quality = 'sharp';
  else if (variance > 100) quality = 'acceptable';
  else if (variance > 30) quality = 'slightly-blurry';
  else quality = 'blurry';
  return { variance: Math.round(variance), quality };
}

function detectNoise(pixels, width, height) {
  let noiseSum = 0;
  let count = 0;
  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      const idx = y * width + x;
      const p = pixels[idx];
      const r = (p >> 16) & 0xff;
      const g = (p >> 8) & 0xff;
      const b = p & 0xff;
      const neighbors = [
        pixels[(y - 1) * width + x], pixels[(y + 1) * width + x],
        pixels[y * width + x - 1], pixels[y * width + x + 1],
      ];
      let neighborAvg = { r: 0, g: 0, b: 0 };
      for (const n of neighbors) {
        neighborAvg.r += (n >> 16) & 0xff;
        neighborAvg.g += (n >> 8) & 0xff;
        neighborAvg.b += n & 0xff;
      }
      neighborAvg.r /= 4; neighborAvg.g /= 4; neighborAvg.b /= 4;
      const diff = Math.sqrt((r - neighborAvg.r) ** 2 + (g - neighborAvg.g) ** 2 + (b - neighborAvg.b) ** 2);
      noiseSum += diff;
      count++;
    }
  }
  const noiseLevel = noiseSum / count;
  let quality;
  if (noiseLevel < 3) quality = 'clean';
  else if (noiseLevel < 8) quality = 'low-noise';
  else if (noiseLevel < 15) quality = 'moderate-noise';
  else quality = 'noisy';
  return { level: Math.round(noiseLevel * 10) / 10, quality };
}

function detectExposure(pixels) {
  let totalBrightness = 0;
  let tooDark = 0;
  let tooBright = 0;
  const n = pixels.length;
  for (let i = 0; i < n; i++) {
    const p = pixels[i];
    const brightness = ((p >> 16) & 0xff) * 0.299 + ((p >> 8) & 0xff) * 0.587 + (p & 0xff) * 0.114;
    totalBrightness += brightness;
    if (brightness < 25) tooDark++;
    if (brightness > 230) tooBright++;
  }
  const avgBrightness = totalBrightness / n;
  const darkRatio = tooDark / n;
  const brightRatio = tooBright / n;
  let exposure;
  if (avgBrightness < 50) exposure = 'underexposed';
  else if (avgBrightness < 80) exposure = 'slightly-dark';
  else if (avgBrightness > 200) exposure = 'overexposed';
  else if (avgBrightness > 170) exposure = 'slightly-bright';
  else exposure = 'well-exposed';

  if (darkRatio > 0.5) exposure = 'underexposed';
  if (brightRatio > 0.5) exposure = 'overexposed';

  return {
    averageBrightness: Math.round(avgBrightness),
    darkPixelRatio: Math.round(darkRatio * 100),
    brightPixelRatio: Math.round(brightRatio * 100),
    exposure,
  };
}

function analyzeComposition(width, height, pixels) {
  const thirdW = width / 3;
  const thirdH = height / 3;

  const regions = [
    { name: 'top-left', x1: 0, y1: 0, x2: thirdW, y2: thirdH },
    { name: 'top-center', x1: thirdW, y1: 0, x2: 2 * thirdW, y2: thirdH },
    { name: 'top-right', x1: 2 * thirdW, y1: 0, x2: width, y2: thirdH },
    { name: 'middle-left', x1: 0, y1: thirdH, x2: thirdW, y2: 2 * thirdH },
    { name: 'center', x1: thirdW, y1: thirdH, x2: 2 * thirdW, y2: 2 * thirdH },
    { name: 'middle-right', x1: 2 * thirdW, y1: thirdH, x2: width, y2: 2 * thirdH },
    { name: 'bottom-left', x1: 0, y1: 2 * thirdH, x2: thirdW, y2: height },
    { name: 'bottom-center', x1: thirdW, y1: 2 * thirdH, x2: 2 * thirdW, y2: height },
    { name: 'bottom-right', x1: 2 * thirdW, y1: 2 * thirdH, x2: width, y2: height },
  ];

  const regionWeights = [];
  let totalWeight = 0;

  for (const region of regions) {
    let regionSum = 0;
    let regionCount = 0;
    const stepX = Math.max(1, Math.floor((region.x2 - region.x1) / 20));
    const stepY = Math.max(1, Math.floor((region.y2 - region.y1) / 20));
    for (let y = Math.floor(region.y1); y < Math.min(region.y2, height); y += stepY) {
      for (let x = Math.floor(region.x1); x < Math.min(region.x2, width); x += stepX) {
        const p = pixels[y * width + x];
        const brightness = ((p >> 16) & 0xff) * 0.299 + ((p >> 8) & 0xff) * 0.587 + (p & 0xff) * 0.114;
        regionSum += brightness;
        regionCount++;
      }
    }
    const avgBrightness = regionCount > 0 ? regionSum / regionCount : 0;
    regionWeights.push({ name: region.name, weight: avgBrightness });
    totalWeight += avgBrightness;
  }

  let horizontalBalance = 0;
  let verticalBalance = 0;
  for (const rw of regionWeights) {
    if (rw.name.includes('left')) horizontalBalance -= rw.weight / totalWeight;
    if (rw.name.includes('right')) horizontalBalance += rw.weight / totalWeight;
    if (rw.name.includes('top')) verticalBalance -= rw.weight / totalWeight;
    if (rw.name.includes('bottom')) verticalBalance += rw.weight / totalWeight;
  }

  const symmetry = {
    horizontal: Math.round((1 - Math.abs(horizontalBalance)) * 100),
    vertical: Math.round((1 - Math.abs(verticalBalance)) * 100),
  };
  const overallSymmetry = Math.round((symmetry.horizontal + symmetry.vertical) / 2);

  const focalPoints = regionWeights
    .filter(rw => rw.name !== 'center')
    .sort((a, b) => b.weight - a.weight)
    .slice(0, 3)
    .map(rw => rw.name);

  return {
    ruleOfThirds: {
      regionWeights: regionWeights.map(rw => ({ ...rw, percentage: Math.round((rw.weight / totalWeight) * 100) })),
      focalPoints,
    },
    symmetry,
    overallSymmetry,
    visualBalance: overallSymmetry > 70 ? 'balanced' : overallSymmetry > 40 ? 'slightly-unbalanced' : 'unbalanced',
    aspectRatio: Math.round((width / height) * 100) / 100,
  };
}

function detectPatterns(pixels, width, height) {
  const patterns = [];

  let totalHorizontalVariance = 0;
  let totalVerticalVariance = 0;
  let rowCount = 0;
  let colCount = 0;

  for (let y = 0; y < height; y += 5) {
    let rowSum = 0;
    let rowSumSq = 0;
    let count = 0;
    for (let x = 0; x < width; x += 3) {
      const p = pixels[y * width + x];
      const gray = ((p >> 16) & 0xff) * 0.299 + ((p >> 8) & 0xff) * 0.587 + (p & 0xff) * 0.114;
      rowSum += gray;
      rowSumSq += gray * gray;
      count++;
    }
    if (count > 1) {
      const mean = rowSum / count;
      const variance = rowSumSq / count - mean * mean;
      totalHorizontalVariance += variance;
      rowCount++;
    }
  }

  for (let x = 0; x < width; x += 5) {
    let colSum = 0;
    let colSumSq = 0;
    let count = 0;
    for (let y = 0; y < height; y += 3) {
      const p = pixels[y * width + x];
      const gray = ((p >> 16) & 0xff) * 0.299 + ((p >> 8) & 0xff) * 0.587 + (p & 0xff) * 0.114;
      colSum += gray;
      colSumSq += gray * gray;
      count++;
    }
    if (count > 1) {
      const mean = colSum / count;
      const variance = colSumSq / count - mean * mean;
      totalVerticalVariance += variance;
      colCount++;
    }
  }

  const avgHorizontalVar = rowCount > 0 ? totalHorizontalVariance / rowCount : 0;
  const avgVerticalVar = colCount > 0 ? totalVerticalVariance / colCount : 0;

  const stripeScore = Math.min(1, (avgHorizontalVar + avgVerticalVar) / 5000);
  if (stripeScore > 0.3) {
    patterns.push({ pattern: 'stripes', confidence: Math.round(stripeScore * 100) / 100, type: avgHorizontalVar > avgVerticalVar ? 'horizontal' : 'vertical' });
  }

  let dotCount = 0;
  const stepX = Math.max(1, Math.floor(width / 40));
  const stepY = Math.max(1, Math.floor(height / 40));
  for (let y = stepY; y < height - stepY; y += stepY) {
    for (let x = stepX; x < width - stepX; x += stepX) {
      const p = pixels[y * width + x];
      const gray = ((p >> 16) & 0xff) * 0.299 + ((p >> 8) & 0xff) * 0.587 + (p & 0xff) * 0.114;
      const neighbors = [];
      for (let dy = -1; dy <= 1; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          if (dx === 0 && dy === 0) continue;
          const np = pixels[(y + dy * stepY) * width + (x + dx * stepX)];
          const ng = ((np >> 16) & 0xff) * 0.299 + ((np >> 8) & 0xff) * 0.587 + (np & 0xff) * 0.114;
          neighbors.push(ng);
        }
      }
      const avgNeighbor = neighbors.reduce((a, b) => a + b, 0) / neighbors.length;
      if (Math.abs(gray - avgNeighbor) > 40) {
        dotCount++;
      }
    }
  }
  const totalSamplePoints = Math.floor(width / stepX) * Math.floor(height / stepY);
  const dotDensity = dotCount / totalSamplePoints;
  if (dotDensity > 0.15) {
    patterns.push({ pattern: 'dots', confidence: Math.round(Math.min(0.9, dotDensity * 2) * 100) / 100, density: Math.round(dotDensity * 100) });
  }

  if (stripeScore > 0.2 && dotDensity > 0.1) {
    patterns.push({ pattern: 'mixed', confidence: 0.4 });
  }

  return { patterns, textureScore: Math.round((stripeScore + dotDensity) * 50), textureType: patterns.length > 0 ? patterns[0].pattern : 'smooth' };
}

function assessQuality(pixels, width, height) {
  const laplacian = computeLaplacian(width, height, pixels);
  const blur = detectBlur(laplacian);
  const noise = detectNoise(pixels, width, height);
  const exposure = detectExposure(pixels);

  let score = 100;
  if (blur.quality === 'blurry') score -= 30;
  else if (blur.quality === 'slightly-blurry') score -= 15;
  else if (blur.quality === 'acceptable') score -= 5;

  if (noise.quality === 'noisy') score -= 25;
  else if (noise.quality === 'moderate-noise') score -= 12;
  else if (noise.quality === 'low-noise') score -= 3;

  if (exposure.exposure === 'underexposed' || exposure.exposure === 'overexposed') score -= 20;
  else if (exposure.exposure === 'slightly-dark' || exposure.exposure === 'slightly-bright') score -= 8;

  return {
    score: Math.max(0, Math.min(100, score)),
    blur,
    noise,
    exposure,
    resolution: { width, height, megapixels: Math.round((width * height / 1000000) * 100) / 100 },
  };
}

function extractUrlFeatures(imageUrl) {
  const lower = imageUrl.toLowerCase();
  const words = lower.replace(/[^a-z0-9\s-]/g, ' ').split(/\s+/).filter(Boolean);

  const detectedColors = [];
  for (const [color, range] of Object.entries(COLOR_RANGES)) {
    if (words.some(w => w === color || w.includes(color))) {
      detectedColors.push(color);
    }
  }

  const detectedShapes = [];
  for (const [shape, keywords] of Object.entries(SHAPE_KEYWORDS)) {
    if (keywords.some(k => words.some(w => w === k || w.includes(k)))) {
      detectedShapes.push(shape);
    }
  }

  const detectedMaterials = [];
  for (const [material, keywords] of Object.entries(MATERIAL_KEYWORDS)) {
    if (keywords.some(k => words.some(w => w === k || w.includes(k)))) {
      detectedMaterials.push(material);
    }
  }

  return { detectedColors, detectedShapes, detectedMaterials, words };
}

function inferProductCategory(features) {
  const { words, detectedMaterials } = features;
  const allWords = words.join(' ');

  for (const rule of CATEGORY_RULES) {
    const hits = rule.keywords.filter(k => allWords.includes(k));
    if (hits.length > 0) {
      return rule.category;
    }
  }

  if (detectedMaterials.includes('leather')) return 'Leather Goods';
  if (detectedMaterials.includes('fabric')) return 'Textiles';
  if (detectedMaterials.includes('glass')) return 'Glassware';
  if (detectedMaterials.includes('metal')) return 'Hardware';

  return 'General Product';
}

function generateTags({ imageUrl, maxTags = 5 }) {
  const features = extractUrlFeatures(imageUrl);
  const category = inferProductCategory(features);
  const tags = [];

  tags.push({ tag: category.toLowerCase(), confidence: 0.92 });

  for (const color of features.detectedColors.slice(0, 2)) {
    tags.push({ tag: color, confidence: 0.88 });
  }
  for (const shape of features.detectedShapes.slice(0, 2)) {
    tags.push({ tag: shape, confidence: 0.82 });
  }
  for (const material of features.detectedMaterials.slice(0, 1)) {
    tags.push({ tag: material, confidence: 0.80 });
  }

  const usageHints = USAGE_HINTS[category] || ['product'];
  tags.push({ tag: usageHints[0], confidence: 0.75 });

  tags.sort((a, b) => b.confidence - a.confidence);

  return {
    imageUrl,
    tags: tags.slice(0, maxTags),
    model: 'ProductLens-ViT',
    analyzedAt: new Date().toISOString(),
  };
}

function computeFeatureVector(imageData) {
  const features = [];
  const { dominantColors, colorHarmony, shapes, quality, composition, texture } = imageData;

  for (const color of (dominantColors || []).slice(0, 3)) {
    features.push(color.hsl.h / 360);
    features.push(color.hsl.s / 100);
    features.push(color.hsl.l / 100);
  }
  while (features.length < 9) features.push(0);

  features.push((quality?.blur?.variance || 0) / 1000);
  features.push((quality?.noise?.level || 0) / 20);
  features.push((quality?.exposure?.averageBrightness || 128) / 255);

  features.push((composition?.symmetry?.horizontal || 0) / 100);
  features.push((composition?.symmetry?.vertical || 0) / 100);

  features.push((texture?.textureScore || 0) / 100);

  return features;
}

function cosineSimilarity(a, b) {
  if (a.length !== b.length) return 0;
  let dotProduct = 0, normA = 0, normB = 0;
  for (let i = 0; i < a.length; i++) {
    dotProduct += a[i] * b[i];
    normA += a[i] * a[i];
    normB += b[i] * b[i];
  }
  return normA && normB ? dotProduct / (Math.sqrt(normA) * Math.sqrt(normB)) : 0;
}

function findSimilarProducts(targetFeatures, productDatabase, topK = 5) {
  const targetVector = computeFeatureVector(targetFeatures);
  const scored = productDatabase.map(product => ({
    ...product,
    similarity: cosineSimilarity(targetVector, product.features),
  }));
  return scored.sort((a, b) => b.similarity - a.similarity).slice(0, topK);
}

function detectAttributes(pixels, width, height) {
  const attributes = [];

  const dominantColors = extractDominantColors(pixels, 3);
  for (const color of dominantColors) {
    attributes.push({ type: 'color', value: color.name, confidence: color.percentage / 100 });
  }

  const edges = computeEdgeMap(width, height, pixels);
  const textureResult = detectPatterns(pixels, width, height);
  if (textureResult.patterns.length > 0) {
    for (const pattern of textureResult.patterns) {
      attributes.push({ type: 'pattern', value: pattern.pattern, confidence: pattern.confidence });
    }
  } else {
    attributes.push({ type: 'texture', value: 'smooth', confidence: 0.7 });
  }

  const brightness = dominantColors.reduce((sum, c) => sum + c.hsl.l, 0) / Math.max(dominantColors.length, 1);
  if (brightness > 70) attributes.push({ type: 'tone', value: 'light', confidence: 0.8 });
  else if (brightness < 30) attributes.push({ type: 'tone', value: 'dark', confidence: 0.8 });
  else attributes.push({ type: 'tone', value: 'medium', confidence: 0.7 });

  const saturation = dominantColors.reduce((sum, c) => sum + c.hsl.s, 0) / Math.max(dominantColors.length, 1);
  if (saturation > 60) attributes.push({ type: 'saturation', value: 'vivid', confidence: 0.75 });
  else if (saturation > 30) attributes.push({ type: 'saturation', value: 'moderate', confidence: 0.7 });
  else attributes.push({ type: 'saturation', value: 'muted', confidence: 0.7 });

  const textPresence = detectTextPresence(pixels, width, height);
  if (textPresence.detected) {
    attributes.push({ type: 'text', value: 'present', confidence: textPresence.confidence });
  }

  return attributes;
}

function detectTextPresence(pixels, width, height) {
  let horizontalTransitions = 0;
  let verticalTransitions = 0;
  const threshold = 30;
  const stepX = Math.max(1, Math.floor(width / 100));
  const stepY = Math.max(1, Math.floor(height / 100));

  for (let y = 0; y < height; y += stepY) {
    let prevGray = -1;
    for (let x = 0; x < width; x += stepX) {
      const p = pixels[y * width + x];
      const gray = ((p >> 16) & 0xff) * 0.299 + ((p >> 8) & 0xff) * 0.587 + (p & 0xff) * 0.114;
      if (prevGray >= 0 && Math.abs(gray - prevGray) > threshold) {
        horizontalTransitions++;
      }
      prevGray = gray;
    }
  }

  for (let x = 0; x < width; x += stepX) {
    let prevGray = -1;
    for (let y = 0; y < height; y += stepY) {
      const p = pixels[y * width + x];
      const gray = ((p >> 16) & 0xff) * 0.299 + ((p >> 8) & 0xff) * 0.587 + (p & 0xff) * 0.114;
      if (prevGray >= 0 && Math.abs(gray - prevGray) > threshold) {
        verticalTransitions++;
      }
      prevGray = gray;
    }
  }

  const totalTransitions = horizontalTransitions + verticalTransitions;
  const area = width * height;
  const transitionDensity = totalTransitions / Math.sqrt(area);

  const detected = transitionDensity > 0.5;
  const confidence = Math.min(0.9, transitionDensity / 2);

  return { detected, confidence, transitionDensity: Math.round(transitionDensity * 100) / 100 };
}

function suggestEnhancements(quality, composition) {
  const suggestions = [];

  if (quality.blur.quality === 'blurry' || quality.blur.quality === 'slightly-blurry') {
    suggestions.push({
      type: 'sharpness',
      priority: quality.blur.quality === 'blurry' ? 'high' : 'medium',
      message: `Image is ${quality.blur.quality} (Laplacian variance: ${quality.blur.variance})`,
      action: 'Apply sharpening filter or re-capture with better focus',
    });
  }

  if (quality.noise.quality === 'noisy' || quality.noise.quality === 'moderate-noise') {
    suggestions.push({
      type: 'noise',
      priority: quality.noise.quality === 'noisy' ? 'high' : 'medium',
      message: `Noise level: ${quality.noise.quality} (score: ${quality.noise.level})`,
      action: 'Apply denoise filter or use lower ISO in future captures',
    });
  }

  if (quality.exposure.exposure === 'underexposed') {
    suggestions.push({
      type: 'brightness',
      priority: 'high',
      message: 'Image is significantly underexposed',
      action: 'Increase brightness by 30-50% or adjust exposure +2 stops',
    });
  } else if (quality.exposure.exposure === 'overexposed') {
    suggestions.push({
      type: 'brightness',
      priority: 'high',
      message: 'Image is significantly overexposed',
      action: 'Decrease brightness by 20-40% or adjust exposure -2 stops',
    });
  } else if (quality.exposure.exposure === 'slightly-dark') {
    suggestions.push({
      type: 'brightness',
      priority: 'low',
      message: 'Image is slightly dark',
      action: 'Increase brightness by 10-15%',
    });
  }

  if (composition && composition.visualBalance === 'unbalanced') {
    suggestions.push({
      type: 'composition',
      priority: 'medium',
      message: 'Image has poor visual balance',
      action: 'Recompose using rule of thirds or adjust crop to center the subject',
    });
  }

  if (quality.score > 80) {
    suggestions.push({
      type: 'overall',
      priority: 'info',
      message: `Good image quality (score: ${quality.score}/100)`,
      action: 'No major enhancements needed',
    });
  }

  return suggestions;
}

function analyzeImageFromPixels(pixels, width, height, options = {}) {
  const { maxColors = 5, detectShapesFlag = true, analyzeCompositionFlag = true } = options;

  const dominantColors = extractDominantColors(pixels, maxColors);
  const colorHarmony = analyzeColorHarmony(dominantColors);
  const palette = generatePalette(dominantColors);

  let shapeResult = { shapes: [], shapeCounts: {}, primaryShape: 'unknown', contourCount: 0 };
  if (detectShapesFlag) {
    const edges = computeEdgeMap(width, height, pixels);
    shapeResult = detectShapes(edges, width, height);
  }

  const quality = assessQuality(pixels, width, height);

  let composition = null;
  if (analyzeCompositionFlag) {
    composition = analyzeComposition(width, height, pixels);
  }

  const texture = detectPatterns(pixels, width, height);
  const attributes = detectAttributes(pixels, width, height);
  const enhancements = suggestEnhancements(quality, composition);

  return {
    colors: { dominant: dominantColors, harmony: colorHarmony, palette },
    shapes: shapeResult,
    texture,
    composition,
    quality_score: quality.score,
    quality_details: quality,
    attributes,
    enhancements,
    analyzedAt: new Date().toISOString(),
  };
}

function generateTagsFromPixels(pixels, width, height, imageUrl, maxTags = 5) {
  const analysis = analyzeImageFromPixels(pixels, width, height);
  const features = extractUrlFeatures(imageUrl);
  const category = inferProductCategory(features);
  const tags = [];

  tags.push({ tag: category.toLowerCase(), confidence: 0.92, source: 'url-keyword' });

  for (const color of analysis.colors.dominant.slice(0, 2)) {
    tags.push({ tag: color.name, confidence: 0.85 + color.percentage / 200, source: 'pixel-analysis' });
  }

  if (analysis.shapes.primaryShape !== 'unknown') {
    tags.push({ tag: analysis.shapes.primaryShape, confidence: 0.75, source: 'shape-detection' });
  }

  for (const attr of analysis.attributes.filter(a => a.confidence > 0.6).slice(0, 2)) {
    tags.push({ tag: attr.value, confidence: attr.confidence, source: 'attribute-detection' });
  }

  tags.sort((a, b) => b.confidence - a.confidence);

  return {
    imageUrl,
    tags: tags.slice(0, maxTags),
    analysis,
    model: 'ProductLens-ViT',
    analyzedAt: new Date().toISOString(),
  };
}

export {
  extractUrlFeatures,
  inferProductCategory,
  generateTags,
  extractDominantColors,
  analyzeColorHarmony,
  generatePalette,
  computeEdgeMap,
  findContours,
  classifyShape,
  detectShapes,
  computeLaplacian,
  detectBlur,
  detectNoise,
  detectExposure,
  analyzeComposition,
  detectPatterns,
  assessQuality,
  computeFeatureVector,
  cosineSimilarity,
  findSimilarProducts,
  detectAttributes,
  detectTextPresence,
  suggestEnhancements,
  analyzeImageFromPixels,
  generateTagsFromPixels,
  rgbToHsl,
  hslToRgb,
  classifyColor,
  COLOR_RANGES,
  SHAPE_KEYWORDS,
  MATERIAL_KEYWORDS,
  CATEGORY_RULES,
};

export default {
  extractUrlFeatures,
  inferProductCategory,
  generateTags,
  extractDominantColors,
  analyzeColorHarmony,
  generatePalette,
  detectShapes,
  detectBlur,
  detectNoise,
  detectExposure,
  analyzeComposition,
  detectPatterns,
  assessQuality,
  findSimilarProducts,
  detectAttributes,
  suggestEnhancements,
  analyzeImageFromPixels,
  generateTagsFromPixels,
};
