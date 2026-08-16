import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import {
  generateTags,
  extractDominantColors,
  classifyShape,
  detectBlur,
  detectNoise,
  detectExposure,
  analyzeComposition,
  detectPatterns,
  assessQuality,
  findSimilarProducts,
  detectAttributes,
  analyzeImageFromPixels,
  generateTagsFromPixels,
} from "./tagger.js";

const server = new Server(
  { name: "productlens-vit", version: "1.0.0" },
  { capabilities: { tools: {} } }
);

server.setRequestHandler("tools/list", async () => ({
  tools: [
    {
      name: "analyze_image",
      description: "Analyze image pixels for colors, shapes, quality, patterns, and composition",
      inputSchema: {
        type: "object",
        properties: {
          pixels: { type: "array", description: "2D array of RGB pixel values [[r,g,b], ...]" },
          width: { type: "number", description: "Image width in pixels" },
          height: { type: "number", description: "Image height in pixels" },
        },
        required: ["pixels", "width", "height"],
      },
    },
    {
      name: "generate_tags",
      description: "Generate product tags from image name, URL, or metadata",
      inputSchema: {
        type: "object",
        properties: {
          name: { type: "string", description: "Product name" },
          url: { type: "string", description: "Product URL" },
          category: { type: "string", description: "Product category" },
        },
      },
    },
    {
      name: "extract_colors",
      description: "Extract dominant colors from pixel data",
      inputSchema: {
        type: "object",
        properties: {
          pixels: { type: "array", description: "Array of RGB pixel values" },
        },
        required: ["pixels"],
      },
    },
    {
      name: "assess_quality",
      description: "Assess image quality (blur, noise, exposure, composition)",
      inputSchema: {
        type: "object",
        properties: {
          pixels: { type: "array", description: "2D array of RGB pixel values" },
          width: { type: "number" },
          height: { type: "number" },
        },
        required: ["pixels", "width", "height"],
      },
    },
    {
      name: "detect_shapes",
      description: "Detect and classify shapes in pixel data",
      inputSchema: {
        type: "object",
        properties: {
          pixels: { type: "array", description: "2D array of RGB pixel values" },
          width: { type: "number" },
          height: { type: "number" },
        },
        required: ["pixels", "width", "height"],
      },
    },
  ],
}));

server.setRequestHandler("tools/call", async (req) => {
  const { name, arguments: args } = req.params;

  switch (name) {
    case "analyze_image": {
      const { pixels, width, height } = args as any;
      const result = analyzeImageFromPixels(pixels, width, height);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    }
    case "generate_tags": {
      const { name, url, category } = args as any;
      const result = generateTags(name, url, category);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    }
    case "extract_colors": {
      const { pixels } = args as any;
      const result = extractDominantColors(pixels);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    }
    case "assess_quality": {
      const { pixels, width, height } = args as any;
      const result = assessQuality(pixels, width, height);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    }
    case "detect_shapes": {
      const { pixels, width, height } = args as any;
      const result = detectShapes(pixels, width, height);
      return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
    }
    default:
      throw new Error(`Unknown tool: ${name}`);
  }
});

export { server };
