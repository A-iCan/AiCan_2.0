#!/usr/bin/env node
/**
 * MANIFEST VALIDATION SCRIPT
 * Validates OpenStoryManifest v2.5.1 schema compliance
 * Run: node scripts/validate-manifest.mjs <path-to-manifest.json>
 */

import { readFileSync } from 'fs';

const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  cyan: '\x1b[36m'
};

function log(msg, color = 'reset') {
  console.log(`${colors[color]}${msg}${colors.reset}`);
}

// OpenStoryManifest v2.5.1 Schema
const schema = {
  required: ['title', 'author', 'createdAt', 'slides', 'meta'],
  optional: ['language'],
  slide_required: ['id', 'title', 'image', 'audio'],
  slide_optional: ['caption', 'captionLanguage', 'captionConfidence', 'audioDuration', 'durationSec'],
  meta_required: ['sourceUrl', 'extractedAt', 'extractorVersion'],
  meta_optional: ['totalAssets', 'uniqueAssets', 'dedupedAssets', 'audioLanguages', 'consistencyScore', 'textExtractionEnabled', 'dynamicWaitEnabled']
};

// Validation results
const results = {
  errors: [],
  warnings: [],
  info: []
};

function validate(manifestPath) {
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  log('OpenStoryManifest v2.5.1 Validator', 'cyan');
  log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  
  // Load manifest
  let manifest;
  try {
    const content = readFileSync(manifestPath, 'utf-8');
    manifest = JSON.parse(content);
    log('✅ Valid JSON format', 'green');
  } catch (err) {
    log(`❌ Invalid JSON: ${err.message}`, 'red');
    return false;
  }
  
  // Check required top-level fields
  log('\n📋 Validating required fields...', 'cyan');
  schema.required.forEach(field => {
    if (manifest[field] === undefined) {
      results.errors.push(`Missing required field: ${field}`);
      log(`❌ Missing: ${field}`, 'red');
    } else {
      log(`✅ Present: ${field}`, 'green');
    }
  });
  
  // Check v2.5.1 new fields
  log('\n🆕 Validating v2.5.1 enhancements...', 'cyan');
  
  if (manifest.language) {
    log(`✅ language: "${manifest.language}"`, 'green');
  } else {
    results.warnings.push('Optional field missing: language');
    log(`⚠️  Missing: language (recommended)`, 'yellow');
  }
  
  // Validate slides
  log('\n📄 Validating slides...', 'cyan');
  if (!Array.isArray(manifest.slides)) {
    results.errors.push('slides must be an array');
    log('❌ slides is not an array', 'red');
  } else {
    log(`✅ Found ${manifest.slides.length} slides`, 'green');
    
    // Check first slide structure
    if (manifest.slides.length > 0) {
      const slide = manifest.slides[0];
      
      schema.slide_required.forEach(field => {
        if (slide[field] === undefined) {
          results.errors.push(`Slide 1 missing required: ${field}`);
          log(`❌ Slide missing: ${field}`, 'red');
        } else {
          log(`✅ Slide has: ${field}`, 'green');
        }
      });
      
      // Check v2.5.1 new slide fields
      const newFields = ['captionLanguage', 'captionConfidence', 'audioDuration'];
      newFields.forEach(field => {
        if (slide[field] !== undefined) {
          log(`✅ v2.5.1 field: ${field} = ${slide[field]}`, 'green');
        } else {
          results.warnings.push(`Slide missing new field: ${field}`);
          log(`⚠️  Slide missing: ${field} (v2.5.1 new)`, 'yellow');
        }
      });
      
      // Check if caption has actual text
      if (slide.caption && slide.caption.length > 0) {
        log(`✅ Caption extracted: "${slide.caption.substring(0, 50)}..."`, 'green');
      } else {
        results.info.push('Caption is empty (might be image-only slide)');
        log('ℹ️  Caption is empty', 'yellow');
      }
      
      // Check if audioDuration is not default 4.0
      if (slide.audioDuration && slide.audioDuration !== 4.0) {
        log(`✅ Audio duration detected: ${slide.audioDuration}s (not default)`, 'green');
      } else if (slide.audioDuration === 4.0) {
        results.warnings.push('audioDuration is default 4.0s (might not be detected)');
        log('⚠️  Audio duration is 4.0s (default, not detected)', 'yellow');
      }
    }
  }
  
  // Validate meta
  log('\n🔧 Validating metadata...', 'cyan');
  if (!manifest.meta) {
    results.errors.push('Missing meta object');
    log('❌ Missing: meta', 'red');
  } else {
    schema.meta_required.forEach(field => {
      if (manifest.meta[field] === undefined) {
        results.errors.push(`meta missing required: ${field}`);
        log(`❌ meta missing: ${field}`, 'red');
      } else {
        log(`✅ meta has: ${field}`, 'green');
      }
    });
    
    // Check extractorVersion
    if (manifest.meta.extractorVersion === '2.5.1') {
      log(`✅ extractorVersion: 2.5.1 (correct)`, 'green');
    } else {
      results.warnings.push(`extractorVersion is ${manifest.meta.extractorVersion}, expected 2.5.1`);
      log(`⚠️  extractorVersion: ${manifest.meta.extractorVersion} (expected 2.5.1)`, 'yellow');
    }
    
    // Check v2.5.1 new meta fields
    const newMetaFields = ['audioLanguages', 'consistencyScore', 'textExtractionEnabled', 'dynamicWaitEnabled'];
    newMetaFields.forEach(field => {
      if (manifest.meta[field] !== undefined) {
        log(`✅ v2.5.1 meta: ${field} = ${JSON.stringify(manifest.meta[field])}`, 'green');
      } else {
        results.warnings.push(`meta missing new field: ${field}`);
        log(`⚠️  meta missing: ${field} (v2.5.1 new)`, 'yellow');
      }
    });
  }
  
  // Summary
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  log('VALIDATION SUMMARY', 'cyan');
  log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  
  log(`\n❌ Errors: ${results.errors.length}`, results.errors.length > 0 ? 'red' : 'green');
  results.errors.forEach(err => log(`   - ${err}`, 'red'));
  
  log(`\n⚠️  Warnings: ${results.warnings.length}`, results.warnings.length > 0 ? 'yellow' : 'green');
  results.warnings.forEach(warn => log(`   - ${warn}`, 'yellow'));
  
  log(`\nℹ️  Info: ${results.info.length}`, 'cyan');
  results.info.forEach(info => log(`   - ${info}`, 'cyan'));
  
  if (results.errors.length === 0) {
    log('\n✅ MANIFEST IS VALID', 'green');
    return true;
  } else {
    log('\n❌ MANIFEST HAS ERRORS', 'red');
    return false;
  }
}

// Run validation
const manifestPath = process.argv[2];

if (!manifestPath) {
  console.error('Usage: node validate-manifest.mjs <path-to-manifest.json>');
  process.exit(1);
}

const isValid = validate(manifestPath);
process.exit(isValid ? 0 : 1);

