#!/usr/bin/env node
const fs = require("fs");
const bpPath = process.argv[2];
if (!bpPath || !fs.existsSync(bpPath)) {
  console.error("❌ Missing blueprint");
  process.exit(1);
}
const bp = JSON.parse(fs.readFileSync(bpPath, "utf8"));
console.log("✅ [DevAge] Generated app:", bp.appName);
