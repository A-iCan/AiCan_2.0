#!/usr/bin/env node

/**
 * Ensure the compiled API output is executed as CommonJS.
 * The project root is ESM ("type": "module"), so we create a
 * package.json alongside the compiled server bundle that
 * overrides the module type for Node and Vercel.
 */

const fs = require('fs');
const path = require('path');

const distDir = path.join(__dirname, '..', 'dist');
const apiOutputDir = path.join(distDir, 'api');
const rootPackageJsonPath = path.join(distDir, 'package.json');
const apiPackageJsonPath = path.join(apiOutputDir, 'package.json');

fs.mkdirSync(apiOutputDir, { recursive: true });
fs.writeFileSync(
  apiPackageJsonPath,
  JSON.stringify({ type: 'commonjs' }, null, 2) + '\n',
  'utf8'
);

fs.writeFileSync(
  rootPackageJsonPath,
  JSON.stringify({ type: 'commonjs' }, null, 2) + '\n',
  'utf8'
);

