#!/usr/bin/env node
const fs = require('fs');
const path = require('path');

const audioPath = process.argv[2];
if (!audioPath) {
  console.error('Usage: node update-enclosure-length.js <audio file>');
  process.exit(1);
}

const stats = fs.statSync(audioPath);
const size = stats.size;

const episodesDir = path.join(__dirname, '..', 'episodes');
const files = fs.readdirSync(episodesDir).filter(f => f.endsWith('.json'));

files.forEach(file => {
  const epPath = path.join(episodesDir, file);
  const epData = JSON.parse(fs.readFileSync(epPath));
  if (epData.enclosure && epData.enclosure.url && epData.enclosure.url.includes(path.basename(audioPath))) {
    epData.enclosure.length = size;
    fs.writeFileSync(epPath, JSON.stringify(epData, null, 2));
    console.log(`Updated ${file} with size ${size}`);
  }
});
