#!/usr/bin/env node
/**
 * VERSION COMPARISON SCRIPT
 * Compares two manifest.json files (v2.5.0 vs v2.5.1)
 * Detects regressions and improvements
 * Run: node scripts/compare-versions.mjs <old-manifest> <new-manifest>
 */

import { readFileSync } from 'fs';

const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  cyan: '\x1b[36m',
  bold: '\x1b[1m'
};

function log(msg, color = 'reset') {
  console.log(`${colors[color]}${msg}${colors.reset}`);
}

function loadManifest(path) {
  try {
    const content = readFileSync(path, 'utf-8');
    return JSON.parse(content);
  } catch (err) {
    log(`❌ Error loading ${path}: ${err.message}`, 'red');
    process.exit(1);
  }
}

function compareManifests(oldPath, newPath) {
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  log('OpenStoryManifest Version Comparison', 'cyan');
  log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  
  const old = loadManifest(oldPath);
  const newer = loadManifest(newPath);
  
  log(`\n📄 Old: ${oldPath}`, 'cyan');
  log(`📄 New: ${newPath}`, 'cyan');
  
  // Version comparison
  log('\n🔢 Version Info:', 'cyan');
  log(`   Old: ${old.meta?.extractorVersion || 'unknown'}`, 'yellow');
  log(`   New: ${newer.meta?.extractorVersion || 'unknown'}`, 'green');
  
  // Schema changes
  log('\n📋 Schema Changes:', 'cyan');
  
  const improvements = [];
  const regressions = [];
  const unchanged = [];
  
  // Check new top-level fields
  const newTopFields = Object.keys(newer).filter(k => !old.hasOwnProperty(k));
  if (newTopFields.length > 0) {
    improvements.push(`Added top-level fields: ${newTopFields.join(', ')}`);
    newTopFields.forEach(field => {
      log(`   ✅ NEW: ${field} = ${JSON.stringify(newer[field])}`, 'green');
    });
  }
  
  // Check removed top-level fields
  const removedTopFields = Object.keys(old).filter(k => !newer.hasOwnProperty(k));
  if (removedTopFields.length > 0) {
    regressions.push(`Removed top-level fields: ${removedTopFields.join(', ')}`);
    removedTopFields.forEach(field => {
      log(`   ❌ REMOVED: ${field}`, 'red');
    });
  }
  
  // Check slide schema changes
  if (old.slides?.length > 0 && newer.slides?.length > 0) {
    const oldSlideKeys = Object.keys(old.slides[0]);
    const newSlideKeys = Object.keys(newer.slides[0]);
    
    const newSlideFields = newSlideKeys.filter(k => !oldSlideKeys.includes(k));
    const removedSlideFields = oldSlideKeys.filter(k => !newSlideKeys.includes(k));
    
    if (newSlideFields.length > 0) {
      improvements.push(`Added slide fields: ${newSlideFields.join(', ')}`);
      log('\n📄 Slide Schema Improvements:', 'cyan');
      newSlideFields.forEach(field => {
        log(`   ✅ NEW: ${field} = ${JSON.stringify(newer.slides[0][field])}`, 'green');
      });
    }
    
    if (removedSlideFields.length > 0) {
      regressions.push(`Removed slide fields: ${removedSlideFields.join(', ')}`);
      log('\n📄 Slide Schema Regressions:', 'cyan');
      removedSlideFields.forEach(field => {
        log(`   ❌ REMOVED: ${field}`, 'red');
      });
    }
  }
  
  // Check meta schema changes
  if (old.meta && newer.meta) {
    const oldMetaKeys = Object.keys(old.meta);
    const newMetaKeys = Object.keys(newer.meta);
    
    const newMetaFields = newMetaKeys.filter(k => !oldMetaKeys.includes(k));
    const removedMetaFields = oldMetaKeys.filter(k => !newMetaKeys.includes(k));
    
    if (newMetaFields.length > 0) {
      improvements.push(`Added meta fields: ${newMetaFields.join(', ')}`);
      log('\n🔧 Meta Schema Improvements:', 'cyan');
      newMetaFields.forEach(field => {
        log(`   ✅ NEW: ${field} = ${JSON.stringify(newer.meta[field])}`, 'green');
      });
    }
    
    if (removedMetaFields.length > 0) {
      regressions.push(`Removed meta fields: ${removedMetaFields.join(', ')}`);
      log('\n🔧 Meta Schema Regressions:', 'cyan');
      removedMetaFields.forEach(field => {
        log(`   ❌ REMOVED: ${field}`, 'red');
      });
    }
  }
  
  // Content quality comparison
  log('\n📊 Content Quality Comparison:', 'cyan');
  
  // Slide count
  const oldSlideCount = old.slides?.length || 0;
  const newSlideCount = newer.slides?.length || 0;
  if (newSlideCount > oldSlideCount) {
    improvements.push(`More slides extracted: ${oldSlideCount} → ${newSlideCount}`);
    log(`   ✅ Slide count: ${oldSlideCount} → ${newSlideCount}`, 'green');
  } else if (newSlideCount < oldSlideCount) {
    regressions.push(`Fewer slides extracted: ${oldSlideCount} → ${newSlideCount}`);
    log(`   ❌ Slide count: ${oldSlideCount} → ${newSlideCount}`, 'red');
  } else {
    log(`   ↔️  Slide count: ${newSlideCount} (unchanged)`, 'cyan');
  }
  
  // Caption extraction
  const oldCaptionsWithText = old.slides?.filter(s => s.caption && s.caption.length > 0).length || 0;
  const newCaptionsWithText = newer.slides?.filter(s => s.caption && s.caption.length > 0).length || 0;
  
  if (newCaptionsWithText > oldCaptionsWithText) {
    improvements.push(`More captions extracted: ${oldCaptionsWithText} → ${newCaptionsWithText}`);
    log(`   ✅ Captions: ${oldCaptionsWithText} → ${newCaptionsWithText}`, 'green');
  } else if (newCaptionsWithText < oldCaptionsWithText) {
    regressions.push(`Fewer captions: ${oldCaptionsWithText} → ${newCaptionsWithText}`);
    log(`   ❌ Captions: ${oldCaptionsWithText} → ${newCaptionsWithText}`, 'red');
  } else {
    log(`   ↔️  Captions: ${newCaptionsWithText} (unchanged)`, 'cyan');
  }
  
  // Audio duration variance
  const oldDurations = old.slides?.map(s => s.durationSec || s.audioDuration || 4.0) || [];
  const newDurations = newer.slides?.map(s => s.audioDuration || s.durationSec || 4.0) || [];
  
  const oldUniqueCount = new Set(oldDurations).size;
  const newUniqueCount = new Set(newDurations).size;
  
  if (newUniqueCount > oldUniqueCount) {
    improvements.push(`More varied audio durations: ${oldUniqueCount} → ${newUniqueCount} unique values`);
    log(`   ✅ Audio duration variety: ${oldUniqueCount} → ${newUniqueCount} unique values`, 'green');
  } else if (newUniqueCount < oldUniqueCount) {
    regressions.push(`Less varied durations: ${oldUniqueCount} → ${newUniqueCount}`);
    log(`   ❌ Audio duration variety: ${oldUniqueCount} → ${newUniqueCount}`, 'red');
  } else {
    log(`   ↔️  Audio durations: ${newUniqueCount} unique values`, 'cyan');
  }
  
  // Summary
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  log('COMPARISON SUMMARY', 'cyan');
  log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  
  log(`\n✅ Improvements: ${improvements.length}`, 'green');
  improvements.forEach(imp => log(`   + ${imp}`, 'green'));
  
  log(`\n❌ Regressions: ${regressions.length}`, regressions.length > 0 ? 'red' : 'green');
  regressions.forEach(reg => log(`   - ${reg}`, 'red'));
  
  log(`\n⚠️  Schema Errors: ${results.errors.length}`, results.errors.length > 0 ? 'red' : 'green');
  results.errors.forEach(err => log(`   - ${err}`, 'red'));
  
  log(`\n⚠️  Warnings: ${results.warnings.length}`, results.warnings.length > 0 ? 'yellow' : 'green');
  results.warnings.forEach(warn => log(`   - ${warn}`, 'yellow'));
  
  // Verdict
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  
  if (regressions.length === 0 && results.errors.length === 0) {
    log('✅ NO REGRESSIONS DETECTED', 'green');
    log('✅ BACKWARD COMPATIBLE', 'green');
    return true;
  } else {
    log('❌ REGRESSIONS OR ERRORS DETECTED', 'red');
    log('⚠️  REVIEW REQUIRED', 'yellow');
    return false;
  }
}

// Run comparison
const oldPath = process.argv[2];
const newPath = process.argv[3];

if (!oldPath || !newPath) {
  console.error('Usage: node compare-versions.mjs <old-manifest.json> <new-manifest.json>');
  process.exit(1);
}

const noRegression = compareManifests(oldPath, newPath);
process.exit(noRegression ? 0 : 1);

