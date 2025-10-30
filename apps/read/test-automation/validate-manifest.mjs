#!/usr/bin/env node
// OpenStoryManifest v1 Validator - enforces audio parity and schema compliance
import fs from 'node:fs';

/**
 * Validates OpenStoryManifest v1 format
 * CRITICAL: Enforces audio.length === images.length (no partial runs allowed)
 * 
 * @param {string} manifestPath - Path to manifest.json
 * @returns {{ valid: boolean, errors: string[], stats: object }}
 */
export function validateManifest(manifestPath) {
  const errors = [];
  let stats = {};

  try {
    if (!fs.existsSync(manifestPath)) {
      return { valid: false, errors: ['Manifest file not found'], stats };
    }

    const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));

    // Schema validation
    if (!manifest.format || manifest.format !== 'OpenStoryManifest') {
      errors.push('Invalid format: must be "OpenStoryManifest"');
    }

    if (!manifest.version || manifest.version !== '1.0') {
      errors.push('Invalid version: must be "1.0"');
    }

    if (!manifest.slides || !Array.isArray(manifest.slides)) {
      errors.push('Missing or invalid slides array');
      return { valid: false, errors, stats };
    }

    // Count assets
    const imageCount = manifest.slides.filter(s => s.image).length;
    const audioCount = manifest.slides.filter(s => s.audio).length;
    const slideCount = manifest.slides.length;

    stats = {
      slideCount,
      imageCount,
      audioCount,
      hasParity: imageCount === audioCount,
      parityRate: slideCount > 0 ? Math.round((Math.min(imageCount, audioCount) / slideCount) * 100) : 0
    };

    // CRITICAL P0 Gate: Audio parity enforcement
    if (imageCount !== audioCount) {
      errors.push(`CRITICAL P0: Audio parity violation - images:${imageCount} !== audio:${audioCount}`);
      errors.push(`This indicates incomplete capture. All slides must have both image AND audio.`);
    }

    // Validate each slide
    manifest.slides.forEach((slide, idx) => {
      const slideNum = idx + 1;
      
      if (!slide.id) {
        errors.push(`Slide ${slideNum}: missing id`);
      }
      
      if (!slide.image) {
        errors.push(`Slide ${slideNum}: missing image`);
      }
      
      if (!slide.audio) {
        errors.push(`Slide ${slideNum}: missing audio - PARITY VIOLATION`);
      }

      if (slide.durationSec === undefined || slide.durationSec <= 0) {
        errors.push(`Slide ${slideNum}: invalid or missing durationSec`);
      }
    });

    // Additional validations
    if (!manifest.title || manifest.title.trim() === '') {
      errors.push('Missing or empty title');
    }

    if (!manifest.sourceUrl) {
      errors.push('Missing sourceUrl (required for traceability)');
    }

  } catch (err) {
    errors.push(`Parse error: ${err.message}`);
  }

  return {
    valid: errors.length === 0,
    errors,
    stats
  };
}

/**
 * CLI entry point
 */
if (import.meta.url === `file://${process.argv[1]}`) {
  const manifestPath = process.argv[2];
  
  if (!manifestPath) {
    console.error('Usage: node validate-manifest.mjs <path-to-manifest.json>');
    process.exit(1);
  }

  const result = validateManifest(manifestPath);

  console.log(JSON.stringify(result, null, 2));

  if (!result.valid) {
    console.error(`\n❌ Validation FAILED with ${result.errors.length} error(s)`);
    result.errors.forEach(err => console.error(`   - ${err}`));
    process.exit(1);
  }

  console.log('\n✅ Manifest validation PASSED');
  console.log(`   Slides: ${result.stats.slideCount}`);
  console.log(`   Images: ${result.stats.imageCount}`);
  console.log(`   Audio: ${result.stats.audioCount}`);
  console.log(`   Parity: ${result.stats.hasParity ? '✅ PASS' : '❌ FAIL'}`);
  process.exit(0);
}
