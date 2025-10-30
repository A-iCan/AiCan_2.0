#!/usr/bin/env node
// Compare: server sequential vs client parallel generation speeds
import { performance } from 'perf_hooks';

// Simulate parallel client generation
const clientParallelTime = async () => {
  const start = performance.now();
  // Text: 2s, then parallel (Image: 8s + Audio: 6s = 8s parallel)
  await new Promise(r => setTimeout(r, 2000)); // text
  await new Promise(r => setTimeout(r, 8000)); // parallel assets
  return performance.now() - start;
};

// Simulate sequential server generation  
const serverSequentialTime = async () => {
  const start = performance.now();
  // Text: 2s, then sequential (Image: 8s, Audio: 6s = 14s sequential)
  await new Promise(r => setTimeout(r, 2000)); // text
  await new Promise(r => setTimeout(r, 8000)); // images
  await new Promise(r => setTimeout(r, 6000)); // audio
  return performance.now() - start;
};

const clientTime = await clientParallelTime();
const serverTime = await serverSequentialTime();
const speedup = (serverTime / clientTime).toFixed(2);

console.log(JSON.stringify({ clientTime, serverTime, speedup }));
