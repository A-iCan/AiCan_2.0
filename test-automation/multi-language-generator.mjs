#!/usr/bin/env node
/**
 * Multi-Language Story Generator
 * 
 * Generates stories in multiple languages for field testing.
 * Tests: EN, ES, FR, DE, JA, ZH, VI
 * 
 * Usage: node multi-language-generator.mjs [options]
 * 
 * Options:
 *   --languages=en,es,fr   Generate specific languages (comma-separated)
 *   --with-audio          Include audio generation (slower)
 *   --length=5            Story length (3-10 pages)
 *   --parallel            Generate stories in parallel
 */

import https from 'https';
import { performance } from 'perf_hooks';
import fs from 'fs';
import path from 'path';

const API_ENDPOINT = 'https://ai-can-read.vercel.app/api/generateStory';

const LANGUAGES = {
  en: {
    name: 'English',
    prompts: [
      'A curious cat discovers a magical library',
      'A young inventor builds a flying bicycle',
      'A shy turtle learns to be brave',
      'Two friends plant a rainbow garden',
      'A robot learns about emotions'
    ],
    voice: 'Kore'
  },
  es: {
    name: 'Spanish',
    prompts: [
      'Un gato curioso descubre una biblioteca mágica',
      'Un joven inventor construye una bicicleta voladora',
      'Una tortuga tímida aprende a ser valiente',
      'Dos amigos plantan un jardín arcoíris',
      'Un robot aprende sobre las emociones'
    ],
    voice: 'Aoede'
  },
  fr: {
    name: 'French',
    prompts: [
      'Un chat curieux découvre une bibliothèque magique',
      'Un jeune inventeur construit un vélo volant',
      'Une tortue timide apprend à être courageuse',
      'Deux amis plantent un jardin arc-en-ciel',
      'Un robot apprend les émotions'
    ],
    voice: 'Charon'
  },
  de: {
    name: 'German',
    prompts: [
      'Eine neugierige Katze entdeckt eine magische Bibliothek',
      'Ein junger Erfinder baut ein fliegendes Fahrrad',
      'Eine schüchterne Schildkröte lernt mutig zu sein',
      'Zwei Freunde pflanzen einen Regenbogengarten',
      'Ein Roboter lernt über Emotionen'
    ],
    voice: 'Fenrir'
  },
  ja: {
    name: 'Japanese',
    prompts: [
      '好奇心旺盛な猫が魔法の図書館を発見する',
      '若い発明家が空飛ぶ自転車を作る',
      '恥ずかしがりやの亀が勇敢になることを学ぶ',
      '二人の友達が虹の庭を植える',
      'ロボットが感情について学ぶ'
    ],
    voice: 'Puck'
  },
  zh: {
    name: 'Chinese',
    prompts: [
      '一只好奇的猫发现了一个魔法图书馆',
      '一个年轻的发明家制造了一辆飞行自行车',
      '一只害羞的乌龟学会勇敢',
      '两个朋友种植了一个彩虹花园',
      '一个机器人学习情感'
    ],
    voice: 'Kore'
  },
  vi: {
    name: 'Vietnamese',
    prompts: [
      'Một con mèo tò mò khám phá thư viện ma thuật',
      'Một nhà phát minh trẻ chế tạo xe đạp bay',
      'Một con rùa nhút nhát học cách dũng cảm',
      'Hai người bạn trồng khu vườn cầu vồng',
      'Một robot học về cảm xúc'
    ],
    voice: 'Aoede'
  }
};

const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m',
  cyan: '\x1b[36m',
  magenta: '\x1b[35m'
};

function log(emoji, message, color = colors.reset) {
  console.log(`${color}${emoji} ${message}${colors.reset}`);
}

function pass(message) { log('✅', message, colors.green); }
function fail(message) { log('❌', message, colors.red); }
function warn(message) { log('⚠️', message, colors.yellow); }
function info(message) { log('ℹ️', message, colors.cyan); }

async function httpRequest(url, options = {}) {
  return new Promise((resolve, reject) => {
    const req = https.request(url, options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => resolve({ 
        statusCode: res.statusCode, 
        headers: res.headers, 
        body: data 
      }));
    });
    req.on('error', reject);
    req.setTimeout(60000, () => {
      req.destroy();
      reject(new Error('Request timeout after 60s'));
    });
    if (options.body) {
      req.write(options.body);
    }
    req.end();
  });
}

async function generateStory(languageCode, promptIndex = 0, options = {}) {
  const language = LANGUAGES[languageCode];
  if (!language) {
    throw new Error(`Unknown language: ${languageCode}`);
  }

  const prompt = language.prompts[promptIndex] || language.prompts[0];
  const storyLength = options.length || 5;
  const includeAudio = options.withAudio || false;

  info(`Generating ${language.name} story...`);
  info(`Prompt: "${prompt}"`);

  const payload = {
    prompt,
    language: languageCode,
    storyLength,
    voice: language.voice,
    includeAudio
  };

  const start = performance.now();

  try {
    const response = await httpRequest(API_ENDPOINT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    });

    const duration = Math.round(performance.now() - start);

    if (response.statusCode === 200) {
      const data = JSON.parse(response.body);
      
      if (data.title && data.pages && Array.isArray(data.pages)) {
        pass(`Generated "${data.title}" (${duration}ms)`);
        
        return {
          success: true,
          language: languageCode,
          languageName: language.name,
          title: data.title,
          pageCount: data.pages.length,
          hasAudio: data.pages.some(p => p.narrationAudio),
          hasImages: data.pages.some(p => p.image),
          duration,
          data
        };
      } else {
        fail(`Invalid response structure for ${language.name}`);
        return { success: false, language: languageCode, error: 'Invalid structure' };
      }
    } else {
      fail(`API error (${response.statusCode}) for ${language.name}`);
      return { 
        success: false, 
        language: languageCode, 
        statusCode: response.statusCode,
        error: response.body.substring(0, 200)
      };
    }
  } catch (error) {
    const duration = Math.round(performance.now() - start);
    fail(`Generation failed for ${language.name}: ${error.message}`);
    return { 
      success: false, 
      language: languageCode, 
      error: error.message,
      duration
    };
  }
}

async function saveStory(story, outputDir) {
  const filename = `${story.language}_${story.title.replace(/[^a-zA-Z0-9]/g, '_')}.json`;
  const filepath = path.join(outputDir, filename);
  
  fs.writeFileSync(filepath, JSON.stringify(story.data, null, 2));
  info(`Saved: ${filename}`);
  
  return filepath;
}

async function generateBatch(languages, options = {}) {
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('🌍 Multi-Language Story Generation');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  info(`Languages: ${languages.map(l => LANGUAGES[l]?.name || l).join(', ')}`);
  info(`Story length: ${options.length || 5} pages`);
  info(`Audio: ${options.withAudio ? 'Yes' : 'No'}`);
  info(`Mode: ${options.parallel ? 'Parallel' : 'Sequential'}`);
  console.log('');

  const outputDir = path.join(process.cwd(), 'generated-stories');
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }

  const results = [];
  const startTime = performance.now();

  if (options.parallel) {
    // Generate all stories in parallel
    const promises = languages.map((lang, idx) => 
      generateStory(lang, idx % 5, options)
    );
    
    const storyResults = await Promise.allSettled(promises);
    
    for (let i = 0; i < storyResults.length; i++) {
      const result = storyResults[i];
      if (result.status === 'fulfilled' && result.value.success) {
        const filepath = await saveStory(result.value, outputDir);
        results.push({ ...result.value, filepath });
      } else {
        results.push({ 
          success: false, 
          language: languages[i],
          error: result.reason?.message || 'Unknown error'
        });
      }
    }
  } else {
    // Generate stories sequentially
    for (let i = 0; i < languages.length; i++) {
      const lang = languages[i];
      const story = await generateStory(lang, i % 5, options);
      
      if (story.success) {
        const filepath = await saveStory(story, outputDir);
        results.push({ ...story, filepath });
      } else {
        results.push(story);
      }
      
      // Small delay between sequential requests
      if (i < languages.length - 1) {
        await new Promise(resolve => setTimeout(resolve, 1000));
      }
    }
  }

  const totalTime = Math.round(performance.now() - startTime);

  // Generate report
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📊 Generation Report');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  const successful = results.filter(r => r.success);
  const failed = results.filter(r => !r.success);

  console.log(`✅ Successful: ${successful.length}/${results.length}`);
  console.log(`❌ Failed: ${failed.length}/${results.length}`);
  console.log(`⏱️  Total time: ${(totalTime / 1000).toFixed(1)}s`);
  
  if (successful.length > 0) {
    console.log(`📁 Output: ${outputDir}`);
    console.log('');
    console.log('Generated stories:');
    successful.forEach(s => {
      console.log(`   ${colors.cyan}•${colors.reset} ${s.languageName}: "${s.title}" (${s.pageCount} pages)`);
    });
  }

  if (failed.length > 0) {
    console.log('');
    console.log('Failed:');
    failed.forEach(f => {
      console.log(`   ${colors.red}✗${colors.reset} ${LANGUAGES[f.language]?.name || f.language}: ${f.error}`);
    });
  }

  console.log('');

  // Save report
  const report = {
    timestamp: new Date().toISOString(),
    options,
    results,
    summary: {
      successful: successful.length,
      failed: failed.length,
      total: results.length,
      totalTimeMs: totalTime
    }
  };

  const reportPath = path.join(outputDir, `report-${Date.now()}.json`);
  fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
  info(`Report saved: ${reportPath}`);

  return report;
}

function parseArgs() {
  const args = process.argv.slice(2);
  const options = {
    languages: ['en', 'es', 'fr', 'de', 'ja', 'zh', 'vi'],
    withAudio: false,
    length: 5,
    parallel: false
  };

  for (const arg of args) {
    if (arg.startsWith('--languages=')) {
      options.languages = arg.split('=')[1].split(',').map(l => l.trim());
    } else if (arg === '--with-audio') {
      options.withAudio = true;
    } else if (arg.startsWith('--length=')) {
      options.length = parseInt(arg.split('=')[1], 10);
    } else if (arg === '--parallel') {
      options.parallel = true;
    } else if (arg === '--help' || arg === '-h') {
      console.log(`
Usage: node multi-language-generator.mjs [options]

Options:
  --languages=en,es,fr   Generate specific languages (comma-separated)
                         Available: en, es, fr, de, ja, zh, vi
  --with-audio           Include audio generation (slower, ~10s per page)
  --length=5             Story length (3-10 pages, default: 5)
  --parallel             Generate stories in parallel (faster but may hit rate limits)
  --help, -h             Show this help message

Examples:
  node multi-language-generator.mjs --languages=en,es,fr
  node multi-language-generator.mjs --with-audio --length=3
  node multi-language-generator.mjs --parallel --languages=en,ja,zh
      `);
      process.exit(0);
    }
  }

  return options;
}

async function main() {
  console.log('\n╔══════════════════════════════════════════════════════════════╗');
  console.log('║                                                              ║');
  console.log('║       🌍 Multi-Language Story Generator 🌍                  ║');
  console.log('║                                                              ║');
  console.log('╚══════════════════════════════════════════════════════════════╝\n');

  const options = parseArgs();

  // Validate languages
  const invalidLangs = options.languages.filter(l => !LANGUAGES[l]);
  if (invalidLangs.length > 0) {
    fail(`Invalid languages: ${invalidLangs.join(', ')}`);
    console.log(`Available: ${Object.keys(LANGUAGES).join(', ')}`);
    process.exit(1);
  }

  try {
    const report = await generateBatch(options.languages, options);
    
    console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('💡 Next Steps');
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
    
    if (report.summary.successful > 0) {
      pass('Stories ready for testing!');
      console.log('');
      console.log('1. Open https://ai-can-read.vercel.app');
      console.log('2. Load generated story JSON files');
      console.log('3. Test playback and quality');
      console.log('4. Record with AiCan Rec extension');
      console.log('5. Upload to YouTube');
    } else {
      fail('No stories generated successfully');
      console.log('Check errors above and try again');
    }
    
    console.log('');

    process.exit(report.summary.failed === 0 ? 0 : 1);
  } catch (error) {
    fail(`Generation failed: ${error.message}`);
    console.error(error.stack);
    process.exit(1);
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch(console.error);
}

export { generateStory, generateBatch, LANGUAGES };

