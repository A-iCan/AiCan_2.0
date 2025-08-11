const fs = require('fs');
const { XMLBuilder } = require('fast-xml-parser');
const path = require('path');

function buildFeed() {
  const config = JSON.parse(fs.readFileSync(path.join(__dirname, 'config.json'), 'utf8'));
  const episodesDir = path.join(__dirname, 'episodes');
  const episodes = fs.readdirSync(episodesDir).filter(f => f.endsWith('.json')).map(f => {
    return JSON.parse(fs.readFileSync(path.join(episodesDir, f), 'utf8'));
  });
  const channel = { ...config };
  channel.item = episodes.map(ep => {
    const item = { ...ep };
    return item;
  });
  const feed = {
    rss: {
      '@_version': '2.0',
      '@_xmlns:itunes': 'http://www.itunes.com/dtds/podcast-1.0.dtd',
      '@_xmlns:podcast': 'https://podcastindex.org/namespace/1.0',
      channel
    }
  };
  const builder = new XMLBuilder({ ignoreAttributes: false, format: true, indentBy: '  ', suppressEmptyNode: true });
  const xml = builder.build(feed);
  const feedPath = path.join(__dirname, 'feed', 'feed.xml');
  fs.mkdirSync(path.dirname(feedPath), { recursive: true });
  fs.writeFileSync(feedPath, xml);
  console.log('Feed generated');
}

buildFeed();
