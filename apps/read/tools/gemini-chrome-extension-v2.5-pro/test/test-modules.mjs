/**
 * AUTOMATED MODULE TESTING
 * Tests TextExtractor, DynamicWaitManager, AudioDurationDetector
 */

import { readFileSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Color codes for output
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

// Test results
const results = {
  total: 0,
  passed: 0,
  failed: 0,
  skipped: 0,
  errors: []
};

function test(name, fn) {
  results.total++;
  try {
    fn();
    results.passed++;
    log(`✅ PASS: ${name}`, 'green');
  } catch (err) {
    results.failed++;
    results.errors.push({ test: name, error: err.message });
    log(`❌ FAIL: ${name}`, 'red');
    log(`   Error: ${err.message}`, 'red');
  }
}

function skip(name, reason) {
  results.total++;
  results.skipped++;
  log(`⏭️  SKIP: ${name} (${reason})`, 'yellow');
}

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

function assertEquals(actual, expected, message) {
  if (actual !== expected) {
    throw new Error(`${message}\n  Expected: ${expected}\n  Actual: ${actual}`);
  }
}

// ============================================
// TEST SUITE 1: TextExtractor
// ============================================

log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
log('TEST SUITE 1: TextExtractor Module', 'cyan');
log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');

// Load module using Function constructor to get proper scope
let TextExtractor;
try {
  const moduleCode = readFileSync(join(__dirname, '../src/textExtractor.js'), 'utf-8');
  // Remove browser exports and module exports, return the class
  const cleanCode = moduleCode
    .replace(/\/\/ Export for use in content\.js[\s\S]*$/, '')
    .trim() + '\nreturn TextExtractor;';
  TextExtractor = new Function(cleanCode)();
  log('✅ Module loaded', 'green');
} catch (err) {
  log(`❌ Failed to load module: ${err.message}`, 'red');
  process.exit(1);
}

test('TextExtractor: Class instantiation', () => {
  const extractor = new TextExtractor();
  assert(extractor instanceof TextExtractor, 'Should create instance');
  assert(extractor.patterns, 'Should have patterns');
  assert(extractor.languagePatterns, 'Should have language patterns');
});

test('TextExtractor: Language patterns defined', () => {
  const extractor = new TextExtractor();
  const expected = ['es', 'fr', 'de', 'pt', 'zh', 'ja', 'ko', 'ar', 'ru', 'hi'];
  expected.forEach(lang => {
    assert(extractor.languagePatterns[lang], `Should have ${lang} pattern`);
  });
});

test('TextExtractor: detectLanguage - English', () => {
  const extractor = new TextExtractor();
  const result = extractor.detectLanguage('Hello world, this is a test');
  assertEquals(result.code, 'en', 'Should detect English');
});

test('TextExtractor: detectLanguage - French', () => {
  const extractor = new TextExtractor();
  const result = extractor.detectLanguage('Bonjour, ça va très bien');
  assertEquals(result.code, 'fr', 'Should detect French');
});

test('TextExtractor: detectLanguage - Spanish', () => {
  const extractor = new TextExtractor();
  const result = extractor.detectLanguage('¿Cómo estás? ¡Hola!');
  assertEquals(result.code, 'es', 'Should detect Spanish');
});

test('TextExtractor: detectLanguage - German', () => {
  const extractor = new TextExtractor();
  const result = extractor.detectLanguage('Guten Tag, wie geht es Ihnen? Schöne Größe');
  assertEquals(result.code, 'de', 'Should detect German');
});

test('TextExtractor: detectLanguage - Empty text', () => {
  const extractor = new TextExtractor();
  const result = extractor.detectLanguage('');
  assertEquals(result.code, 'unknown', 'Should return unknown for empty text');
});

test('TextExtractor: normalizeText', () => {
  const extractor = new TextExtractor();
  const input = '  Multiple   spaces\n\nand\tlines  ';
  const result = extractor.normalizeText(input);
  assertEquals(result, 'Multiple spaces and lines', 'Should normalize whitespace');
});

test('TextExtractor: normalizeText - Long text truncation', () => {
  const extractor = new TextExtractor();
  const input = 'x'.repeat(2000);
  const result = extractor.normalizeText(input);
  assert(result.length === 1000, 'Should truncate to 1000 chars');
});

skip('TextExtractor: extractFromSlide (DOM-dependent)', 'Requires DOM environment');

// ============================================
// TEST SUITE 2: DynamicWaitManager
// ============================================

log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
log('TEST SUITE 2: DynamicWaitManager Module', 'cyan');
log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');

// Load module
let DynamicWaitManager;
try {
  const moduleCode = readFileSync(join(__dirname, '../src/dynamicWait.js'), 'utf-8');
  const cleanCode = moduleCode
    .replace(/\/\/ Export for use in content\.js[\s\S]*$/, '')
    .trim() + '\nreturn DynamicWaitManager;';
  DynamicWaitManager = new Function(cleanCode)();
  log('✅ Module loaded', 'green');
} catch (err) {
  log(`❌ Failed to load module: ${err.message}`, 'red');
  process.exit(1);
}

test('DynamicWaitManager: Class instantiation', () => {
  const manager = new DynamicWaitManager();
  assert(manager instanceof DynamicWaitManager, 'Should create instance');
  assertEquals(manager.maxWait, 12000, 'Should have default maxWait');
  assertEquals(manager.idleThreshold, 1500, 'Should have default idleThreshold');
});

test('DynamicWaitManager: Custom options', () => {
  const manager = new DynamicWaitManager({ maxWait: 8000, idleThreshold: 2000 });
  assertEquals(manager.maxWait, 8000, 'Should use custom maxWait');
  assertEquals(manager.idleThreshold, 2000, 'Should use custom idleThreshold');
});

test('DynamicWaitManager: isRelevantAsset', () => {
  const manager = new DynamicWaitManager();
  
  const relevantEntry = { initiatorType: 'img', transferSize: 1000 };
  assert(manager.isRelevantAsset(relevantEntry), 'Should mark image as relevant');
  
  const irrelevantEntry = { initiatorType: 'other', transferSize: 50 };
  assert(!manager.isRelevantAsset(irrelevantEntry), 'Should mark small other as irrelevant');
});

test('DynamicWaitManager: estimateSize', () => {
  const manager = new DynamicWaitManager();
  
  const entry1 = { transferSize: 1000, decodedBodySize: 2000 };
  assertEquals(manager.estimateSize(entry1), 1000, 'Should use transferSize first');
  
  const entry2 = { transferSize: 0, decodedBodySize: 2000 };
  assertEquals(manager.estimateSize(entry2), 2000, 'Should fallback to decodedBodySize');
});

test('DynamicWaitManager: sleep', async () => {
  const manager = new DynamicWaitManager();
  const start = Date.now();
  await manager.sleep(100);
  const elapsed = Date.now() - start;
  assert(elapsed >= 90 && elapsed <= 150, 'Should sleep for approximately 100ms');
});

test('DynamicWaitManager: percentile', () => {
  const manager = new DynamicWaitManager();
  manager.assetTimings = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100];
  
  const p50 = manager.percentile([...manager.assetTimings], 50);
  assert(p50 >= 40 && p50 <= 60, 'Should calculate median');
  
  const p95 = manager.percentile([...manager.assetTimings], 95);
  assert(p95 >= 90, 'Should calculate 95th percentile');
});

skip('DynamicWaitManager: waitUntilAssetsDone (Performance API)', 'Requires browser environment');

// ============================================
// TEST SUITE 3: AudioDurationDetector
// ============================================

log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
log('TEST SUITE 3: AudioDurationDetector Module', 'cyan');
log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');

// Load module
let AudioDurationDetector;
try {
  const moduleCode = readFileSync(join(__dirname, '../src/audioDuration.js'), 'utf-8');
  const cleanCode = moduleCode
    .replace(/\/\/ Export for use in background\.js[\s\S]*$/, '')
    .trim() + '\nreturn AudioDurationDetector;';
  AudioDurationDetector = new Function(cleanCode)();
  log('✅ Module loaded', 'green');
} catch (err) {
  log(`❌ Failed to load module: ${err.message}`, 'red');
  process.exit(1);
}

test('AudioDurationDetector: Class instantiation', () => {
  const detector = new AudioDurationDetector();
  assert(detector instanceof AudioDurationDetector, 'Should create instance');
});

test('AudioDurationDetector: readUint16LE', () => {
  const detector = new AudioDurationDetector();
  const buffer = new Uint8Array([0x01, 0x02]);
  const result = detector.readUint16LE(buffer, 0);
  assertEquals(result, 513, 'Should read little-endian 16-bit value'); // 0x0201 = 513
});

test('AudioDurationDetector: readUint32LE', () => {
  const detector = new AudioDurationDetector();
  const buffer = new Uint8Array([0x01, 0x02, 0x03, 0x04]);
  const result = detector.readUint32LE(buffer, 0);
  assertEquals(result, 67305985, 'Should read little-endian 32-bit value');
});

test('AudioDurationDetector: readUint64LE', () => {
  const detector = new AudioDurationDetector();
  const buffer = new Uint8Array([0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]);
  const result = detector.readUint64LE(buffer, 0);
  assertEquals(result, 1, 'Should read little-endian 64-bit value');
});

test('AudioDurationDetector: detectOggDuration - Invalid format', () => {
  const detector = new AudioDurationDetector();
  const buffer = new Uint8Array([0x00, 0x00, 0x00, 0x00]);
  const result = detector.detectOggDuration(buffer);
  assertEquals(result, -1, 'Should return -1 for non-OGG format');
});

test('AudioDurationDetector: detectOggDuration - Valid OGG header', () => {
  const detector = new AudioDurationDetector();
  // OGG file signature: "OggS"
  const buffer = new Uint8Array([0x4F, 0x67, 0x67, 0x53, ...Array(100).fill(0)]);
  const result = detector.detectOggDuration(buffer);
  // Should attempt to parse (may return -1 if incomplete, but won't crash)
  assert(typeof result === 'number', 'Should return a number');
});

test('AudioDurationDetector: detectMp3Duration - Invalid format', () => {
  const detector = new AudioDurationDetector();
  const buffer = new Uint8Array([0x00, 0x00]);
  const result = detector.detectMp3Duration(buffer, 1000);
  assertEquals(result, -1, 'Should return -1 for non-MP3 format');
});

test('AudioDurationDetector: detectWavDuration - Invalid format', () => {
  const detector = new AudioDurationDetector();
  const buffer = new Uint8Array([0x00, 0x00, 0x00, 0x00]);
  const result = detector.detectWavDuration(buffer);
  assertEquals(result, -1, 'Should return -1 for non-WAV format');
});

test('AudioDurationDetector: detectWavDuration - Valid WAV header', () => {
  const detector = new AudioDurationDetector();
  // WAV file signature: "RIFF"
  const buffer = new Uint8Array([0x52, 0x49, 0x46, 0x46, ...Array(100).fill(0)]);
  const result = detector.detectWavDuration(buffer);
  // Should attempt to parse (may return -1 if incomplete, but won't crash)
  assert(typeof result === 'number', 'Should return a number');
});

skip('AudioDurationDetector: getDuration (Blob API)', 'Requires browser Blob API');
skip('AudioDurationDetector: detectViaAudioAPI (HTML5 Audio)', 'Requires browser Audio API');

// ============================================
// TEST SUITE 4: Integration
// ============================================

log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
log('TEST SUITE 4: Integration Tests', 'cyan');
log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');

test('Integration: All modules export correctly', () => {
  assert(typeof TextExtractor === 'function', 'TextExtractor should be a constructor');
  assert(typeof DynamicWaitManager === 'function', 'DynamicWaitManager should be a constructor');
  assert(typeof AudioDurationDetector === 'function', 'AudioDurationDetector should be a constructor');
});

test('Integration: Multiple instances work independently', () => {
  const extractor1 = new TextExtractor();
  const extractor2 = new TextExtractor();
  
  // Modify one instance
  extractor1.testProperty = 'test';
  
  // Other instance should be unaffected
  assert(!extractor2.testProperty, 'Instances should be independent');
});

test('Integration: Module composition', () => {
  const extractor = new TextExtractor();
  const waitManager = new DynamicWaitManager();
  const audioDetector = new AudioDurationDetector();
  
  // All should work together without conflicts
  assert(extractor, 'TextExtractor created');
  assert(waitManager, 'DynamicWaitManager created');
  assert(audioDetector, 'AudioDurationDetector created');
});

// ============================================
// RESULTS SUMMARY
// ============================================

log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
log('TEST RESULTS SUMMARY', 'cyan');
log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');

log(`\nTotal Tests: ${results.total}`, 'cyan');
log(`✅ Passed: ${results.passed}`, 'green');
log(`❌ Failed: ${results.failed}`, results.failed > 0 ? 'red' : 'green');
log(`⏭️  Skipped: ${results.skipped}`, 'yellow');

const passRate = ((results.passed / (results.total - results.skipped)) * 100).toFixed(1);
log(`\nPass Rate: ${passRate}% (excluding skipped)`, passRate >= 90 ? 'green' : 'red');

if (results.failed > 0) {
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'red');
  log('FAILED TESTS:', 'red');
  results.errors.forEach((err, i) => {
    log(`\n${i + 1}. ${err.test}`, 'red');
    log(`   ${err.error}`, 'red');
  });
}

log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');

// Exit with error code if tests failed
process.exit(results.failed > 0 ? 1 : 0);

