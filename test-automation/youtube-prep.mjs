#!/usr/bin/env node
/**
 * YouTube Content Preparation
 * 
 * Generates optimized metadata for YouTube uploads:
 * - SEO-friendly titles
 * - Engaging descriptions
 * - Relevant tags
 * - Thumbnail suggestions
 * 
 * Usage: node youtube-prep.mjs <story-file.json>
 */

import fs from 'fs';
import path from 'path';

const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  cyan: '\x1b[36m',
  yellow: '\x1b[33m'
};

function log(emoji, message, color = colors.reset) {
  console.log(`${color}${emoji} ${message}${colors.reset}`);
}

function generateYouTubeMetadata(story, languageCode = 'en') {
  const { title, pages } = story;
  const language = story.language || languageCode; // Fallback to passed language
  
  // Language-specific keywords
  const langKeywords = {
    en: ['kids story', 'children\'s book', 'bedtime story', 'read aloud', 'story time'],
    es: ['cuento infantil', 'cuentos para niños', 'historia para dormir', 'lectura en voz alta'],
    fr: ['histoire pour enfants', 'conte', 'histoire du soir', 'lecture'],
    de: ['Kindergeschichte', 'Kinderbuch', 'Gute-Nacht-Geschichte', 'Vorlesen'],
    ja: ['子供向け', '絵本', '読み聞かせ', '物語'],
    zh: ['儿童故事', '童话', '睡前故事', '朗读'],
    vi: ['truyện thiếu nhi', 'truyện cho bé', 'truyện ru ngủ', 'đọc truyện']
  };

  const keywords = langKeywords[language] || langKeywords.en;
  
  // Extract themes from first page
  const firstPage = pages[0]?.text || '';
  const themes = extractThemes(firstPage);
  
  // Generate title variations
  const titleVariations = [
    `${title} | ${keywords[0]}`,
    `${title} - ${keywords[2]} ${language.toUpperCase()}`,
    `📚 ${title} | Read Aloud Story`,
    `${title} | Animated Story for Kids`
  ];

  // Generate description
  const description = generateDescription(story, keywords, themes);
  
  // Generate tags
  const tags = generateTags(title, language, keywords, themes);
  
  return {
    originalTitle: title,
    titleVariations,
    description,
    tags,
    suggestedHashtags: generateHashtags(language, themes),
    thumbnailTips: generateThumbnailTips(story),
    bestTimeToPost: getBestPostTime(language)
  };
}

function extractThemes(text) {
  const themeKeywords = {
    friendship: /friend|buddy|companion|together/i,
    adventure: /adventure|journey|explore|discover/i,
    learning: /learn|discover|understand|realize/i,
    magic: /magic|magical|enchanted|wonder/i,
    courage: /brave|courage|fear|scared|confident/i,
    kindness: /kind|help|share|care|gentle/i,
    nature: /forest|tree|flower|animal|garden/i,
    family: /family|parent|home|love/i
  };

  const themes = [];
  for (const [theme, pattern] of Object.entries(themeKeywords)) {
    if (pattern.test(text)) {
      themes.push(theme);
    }
  }

  return themes.length > 0 ? themes : ['adventure', 'learning'];
}

function generateDescription(story, keywords, themes) {
  const { title, pages } = story;
  const pageCount = pages.length;
  const themeText = themes.slice(0, 2).join(' and ');

  return `📚 ${title}

A heartwarming ${keywords[0]} about ${themeText}! Perfect for ${keywords[2]} or ${keywords[3]}.

📖 Story Details:
• ${pageCount} beautifully illustrated pages
• AI-generated narration with expressive voices
• Engaging story for children ages 3-10
• Educational and entertaining

🎯 What Your Child Will Learn:
• Important life lessons about ${themes[0]}
• Creative imagination and storytelling
• Listening and comprehension skills

👨‍👩‍👧‍👦 Perfect For:
• Bedtime stories
• Quiet time activities  
• Homeschool reading
• ESL/language learning
• Family bonding

🔔 SUBSCRIBE for more amazing stories!
📱 Follow us for daily story content!

#${keywords[0].replace(' ', '')} #${keywords[1].replace(' ', '')} #StoryTime #KidsContent #ChildrensBooks

---

🤖 Created with AiCan Read App
✨ AI-powered storytelling for the next generation

© ${new Date().getFullYear()} AiCan Read. All rights reserved.`;
}

function generateTags(title, language, keywords, themes) {
  const baseTags = [
    title.toLowerCase(),
    `${language} story`,
    ...keywords,
    'animated story',
    'story animation',
    'kids entertainment',
    'children educational',
    'family friendly',
    'read aloud',
    'story narration',
    'bedtime routine'
  ];

  const themeTags = themes.map(t => `${t} story`);
  
  const allTags = [...baseTags, ...themeTags];
  
  // YouTube allows max 500 characters in tags, ~30-40 tags
  return allTags
    .slice(0, 35)
    .map(tag => tag.toLowerCase().trim());
}

function generateHashtags(language, themes) {
  const base = ['#StoryTime', '#KidsStories', '#ChildrensBooks', '#ReadAloud'];
  const themed = themes.map(t => `#${t.charAt(0).toUpperCase() + t.slice(1)}`);
  const lang = `#${language.toUpperCase()}Stories`;
  
  return [...base, ...themed.slice(0, 2), lang].slice(0, 8);
}

function generateThumbnailTips(story) {
  const { title, pages } = story;
  const firstImage = pages[0]?.image;
  
  return {
    useImage: firstImage ? 'Use first page illustration as base' : 'Generate custom thumbnail',
    textOverlay: `Large, bold text: "${title}"`,
    colors: 'Bright, high contrast colors (kids-friendly)',
    faceRule: 'Include character faces if possible (increases CTR)',
    layout: '60% image, 40% text (left or right side)',
    size: '1280x720 pixels (16:9 ratio)',
    tips: [
      'Use large fonts (readable on mobile)',
      'Maximum 3-4 words of text',
      'Bright borders to stand out',
      'Include character emotions (happy, excited)',
      'Test on mobile first'
    ]
  };
}

function getBestPostTime(language) {
  // Optimal posting times by region (UTC)
  const times = {
    en: { region: 'US/UK', time: '14:00-16:00 UTC (9-11am EST)', days: 'Tue/Wed/Thu' },
    es: { region: 'Spain/LATAM', time: '18:00-20:00 UTC', days: 'Wed/Thu/Sat' },
    fr: { region: 'France', time: '17:00-19:00 UTC', days: 'Wed/Sat' },
    de: { region: 'Germany', time: '16:00-18:00 UTC', days: 'Tue/Thu' },
    ja: { region: 'Japan', time: '08:00-10:00 UTC (17:00-19:00 JST)', days: 'Daily' },
    zh: { region: 'China', time: '09:00-11:00 UTC', days: 'Weekend' },
    vi: { region: 'Vietnam', time: '11:00-13:00 UTC', days: 'Daily' }
  };

  return times[language] || times.en;
}

function main() {
  console.log('\n╔══════════════════════════════════════════════════════════════╗');
  console.log('║                                                              ║');
  console.log('║         📺 YouTube Content Preparation 📺                   ║');
  console.log('║                                                              ║');
  console.log('╚══════════════════════════════════════════════════════════════╝\n');

  const args = process.argv.slice(2);
  
  if (args.length === 0) {
    log('ℹ️', 'Usage: node youtube-prep.mjs <story-file.json>', colors.cyan);
    log('ℹ️', 'Or: Batch process all stories in generated-stories/', colors.cyan);
    
    // Batch process
    const storiesDir = path.join(process.cwd(), 'generated-stories');
    if (!fs.existsSync(storiesDir)) {
      log('❌', 'No stories found. Run multi-language-generator.mjs first!', colors.yellow);
      process.exit(1);
    }

    const files = fs.readdirSync(storiesDir)
      .filter(f => f.endsWith('.json') && !f.startsWith('report') && !f.startsWith('audio-test'));

    log('📁', `Found ${files.length} stories. Processing all...`, colors.cyan);
    console.log('');

    files.forEach(file => {
      const filepath = path.join(storiesDir, file);
      const story = JSON.parse(fs.readFileSync(filepath, 'utf8'));
      
      // Extract language from filename (e.g., "en_Story.json" -> "en")
      const langMatch = file.match(/^([a-z]{2})_/);
      const language = langMatch ? langMatch[1] : 'en';
      
      const metadata = generateYouTubeMetadata(story, language);
      
      // Save metadata
      const metadataFile = file.replace('.json', '_youtube_metadata.json');
      const metadataPath = path.join(storiesDir, metadataFile);
      fs.writeFileSync(metadataPath, JSON.stringify(metadata, null, 2));
      
      log('✅', `${file} → YouTube metadata generated`, colors.green);
    });

    log('✨', 'All YouTube metadata generated!', colors.green);
    log('📁', `Output: ${storiesDir}/*_youtube_metadata.json`, colors.cyan);
    
  } else {
    // Single file
    const filepath = args[0];
    
    if (!fs.existsSync(filepath)) {
      log('❌', `File not found: ${filepath}`, colors.yellow);
      process.exit(1);
    }

    const story = JSON.parse(fs.readFileSync(filepath, 'utf8'));
    const metadata = generateYouTubeMetadata(story);
    
    // Display metadata
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log(`${colors.cyan}📚 Original Title:${colors.reset}`);
    console.log(`   ${metadata.originalTitle}\n`);
    
    console.log(`${colors.cyan}📝 YouTube Title Options:${colors.reset}`);
    metadata.titleVariations.forEach((title, i) => {
      console.log(`   ${i + 1}. ${title}`);
    });
    console.log('');
    
    console.log(`${colors.cyan}📄 Description:${colors.reset}`);
    console.log(metadata.description);
    console.log('');
    
    console.log(`${colors.cyan}🏷️  Tags (${metadata.tags.length}):${colors.reset}`);
    console.log(`   ${metadata.tags.slice(0, 10).join(', ')}`);
    console.log(`   ${metadata.tags.slice(10, 20).join(', ')}`);
    console.log(`   ${metadata.tags.slice(20).join(', ')}`);
    console.log('');
    
    console.log(`${colors.cyan}#️⃣  Hashtags:${colors.reset}`);
    console.log(`   ${metadata.suggestedHashtags.join(' ')}`);
    console.log('');
    
    console.log(`${colors.cyan}🖼️  Thumbnail Tips:${colors.reset}`);
    console.log(`   ${metadata.thumbnailTips.textOverlay}`);
    console.log(`   ${metadata.thumbnailTips.colors}`);
    console.log(`   Size: ${metadata.thumbnailTips.size}`);
    console.log('');
    
    console.log(`${colors.cyan}⏰ Best Time to Post:${colors.reset}`);
    console.log(`   Region: ${metadata.bestTimeToPost.region}`);
    console.log(`   Time: ${metadata.bestTimeToPost.time}`);
    console.log(`   Days: ${metadata.bestTimeToPost.days}`);
    console.log('');
    
    // Save
    const metadataFile = filepath.replace('.json', '_youtube_metadata.json');
    fs.writeFileSync(metadataFile, JSON.stringify(metadata, null, 2));
    log('✅', `Metadata saved: ${metadataFile}`, colors.green);
  }

  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
}

main();

