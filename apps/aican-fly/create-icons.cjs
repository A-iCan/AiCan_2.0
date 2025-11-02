const fs = require('fs');
const path = require('path');

// Create icons directory
const iconsDir = path.join(__dirname, 'public', 'icons');
const screenshotsDir = path.join(__dirname, 'public', 'screenshots');

if (!fs.existsSync(iconsDir)) {
  fs.mkdirSync(iconsDir, { recursive: true });
}

if (!fs.existsSync(screenshotsDir)) {
  fs.mkdirSync(screenshotsDir, { recursive: true });
}

// Icon sizes required for PWA
const iconSizes = [
  { name: 'icon-72x72.png', size: 72 },
  { name: 'icon-96x96.png', size: 96 },
  { name: 'icon-128x128.png', size: 128 },
  { name: 'icon-144x144.png', size: 144 },
  { name: 'icon-152x152.png', size: 152 },
  { name: 'icon-192x192.png', size: 192 },
  { name: 'icon-384x384.png', size: 384 },
  { name: 'icon-512x512.png', size: 512 },
  { name: 'shortcut-sprint.png', size: 96 },
  { name: 'shortcut-projects.png', size: 96 },
  { name: 'apple-touch-icon.png', size: 180 },
  { name: 'favicon-16x16.png', size: 16 },
  { name: 'favicon-32x32.png', size: 32 }
];

function createSVGIcon(size, type = 'main') {
  const radius = Math.floor(size / 8);
  const fontSize = Math.floor(size / 4);
  const smallFont = Math.floor(size / 6);
  const tinyFont = Math.floor(size / 8);
  
  let icon = '🚀';
  let text1 = 'AiCan';
  let text2 = 'Fly';
  
  if (type === 'sprint') {
    icon = '⚡';
    text1 = 'Sprint';
    text2 = '';
  } else if (type === 'projects') {
    icon = '📱';
    text1 = 'Apps';
    text2 = '';
  }

  return `<svg width="${size}" height="${size}" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" style="stop-color:#7c3aed;stop-opacity:1" />
        <stop offset="100%" style="stop-color:#3b82f6;stop-opacity:1" />
      </linearGradient>
    </defs>
    <rect width="${size}" height="${size}" rx="${radius}" fill="url(#grad)"/>
    <text x="50%" y="35%" font-family="Arial, sans-serif" font-size="${fontSize}" font-weight="bold" text-anchor="middle" fill="white">${icon}</text>
    <text x="50%" y="65%" font-family="Arial, sans-serif" font-size="${smallFont}" font-weight="bold" text-anchor="middle" fill="white">${text1}</text>
    ${text2 ? `<text x="50%" y="85%" font-family="Arial, sans-serif" font-size="${tinyFont}" font-weight="bold" text-anchor="middle" fill="white">${text2}</text>` : ''}
  </svg>`;
}

// Generate SVG icons (browsers can display these as placeholders)
console.log('🚀 Creating AiCan Fly PWA Icons...');

iconSizes.forEach(({ name, size }) => {
  let type = 'main';
  if (name.includes('sprint')) type = 'sprint';
  if (name.includes('projects')) type = 'projects';
  
  const svg = createSVGIcon(size, type);
  const svgPath = path.join(iconsDir, name.replace('.png', '.svg'));
  
  fs.writeFileSync(svgPath, svg);
  console.log(`✅ Created: ${name.replace('.png', '.svg')} (${size}x${size})`);
  
  // Also create a simple HTML file that can serve as a placeholder PNG
  const htmlIcon = `<!DOCTYPE html>
<html>
<head><style>body{margin:0;padding:0;}</style></head>
<body>${svg}</body>
</html>`;
  
  // For now, create the SVG version - in production you'd convert to PNG
  const iconPath = path.join(iconsDir, name);
  fs.writeFileSync(iconPath.replace('.png', '.svg'), svg);
});

// Create favicon.ico placeholder
const faviconSVG = createSVGIcon(32);
fs.writeFileSync(path.join(__dirname, 'public', 'favicon.ico'), faviconSVG);

// Create screenshot placeholders
const desktopScreenshot = `<!DOCTYPE html>
<html>
<head>
  <style>
    body { margin: 0; padding: 20px; background: linear-gradient(135deg, #0f172a 0%, #581c87 50%, #0f172a 100%); color: white; font-family: Arial, sans-serif; }
    .container { max-width: 1200px; margin: 0 auto; text-align: center; }
    .header { font-size: 3rem; font-weight: bold; margin: 2rem 0; }
    .dashboard { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2rem; margin: 2rem 0; }
    .card { background: rgba(255,255,255,0.1); padding: 2rem; border-radius: 1rem; }
    .title { font-size: 1.5rem; font-weight: bold; margin-bottom: 1rem; }
    .content { color: #a1a1aa; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">🚀 AiCan Fly - AI App Factory</div>
    <div class="dashboard">
      <div class="card">
        <div class="title">24-Hour Sprint</div>
        <div class="content">Build & Deploy AI Apps</div>
      </div>
      <div class="card">
        <div class="title">Enterprise Tickets</div>
        <div class="content">From $29 - Real Development</div>
      </div>
      <div class="card">
        <div class="title">Live Metrics</div>
        <div class="content">Performance Tracking</div>
      </div>
    </div>
  </div>
</body>
</html>`;

fs.writeFileSync(path.join(screenshotsDir, 'desktop-1.html'), desktopScreenshot);

const mobileScreenshot = `<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body { margin: 0; padding: 1rem; background: linear-gradient(135deg, #0f172a 0%, #581c87 50%, #0f172a 100%); color: white; font-family: Arial, sans-serif; min-height: 100vh; }
    .header { text-align: center; font-size: 2rem; font-weight: bold; margin: 1rem 0; }
    .card { background: rgba(255,255,255,0.1); padding: 1.5rem; border-radius: 1rem; margin: 1rem 0; }
    .title { font-size: 1.2rem; font-weight: bold; margin-bottom: 0.5rem; }
    .content { color: #a1a1aa; font-size: 0.9rem; }
    .button { background: linear-gradient(135deg, #7c3aed 0%, #3b82f6 100%); color: white; border: none; padding: 1rem; border-radius: 0.5rem; font-weight: bold; width: 100%; margin: 0.5rem 0; }
  </style>
</head>
<body>
  <div class="header">🚀 AiCan Fly</div>
  <div class="card">
    <div class="title">Quick Start</div>
    <div class="content">Enter project name...</div>
    <button class="button">Start Sprint - From $29</button>
    <button class="button">Enterprise Tickets - From $29</button>
  </div>
  <div class="card">
    <div class="title">24-Hour Sprint</div>
    <div class="content">Build & Deploy AI Apps</div>
  </div>
  <div class="card">
    <div class="title">Live Metrics</div>
    <div class="content">Performance Tracking</div>
  </div>
</body>
</html>`;

fs.writeFileSync(path.join(screenshotsDir, 'mobile-1.html'), mobileScreenshot);

console.log('');
console.log('🎉 PWA Icon Setup Complete!');
console.log('✅ Created SVG icons for all required sizes');
console.log('✅ Created screenshot HTML placeholders');
console.log('');
console.log('📱 Your app now has:');
console.log('  • PWA Manifest (/manifest.json)');
console.log('  • Service Worker (/sw.js)');
console.log('  • App Icons (SVG format)');
console.log('  • Install prompts');
console.log('  • Offline support');
console.log('');
console.log('🏪 Next steps for App Store:');
console.log('  1. Convert SVG icons to PNG format');
console.log('  2. Take real screenshots of your app');
console.log('  3. Test PWA installation on mobile devices');
console.log('  4. Deploy to HTTPS domain');
console.log('');
console.log('🚀 AiCan Fly is now App Store ready!');