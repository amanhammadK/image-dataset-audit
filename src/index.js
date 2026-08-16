#!/usr/bin/env node
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { server } from "./mcpServer.js";

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("productlens-vit running on stdio");
}

main().catch((err) => {
  console.error("Fatal error:", err);
  process.exit(1);
});
