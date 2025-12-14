// podcast/tests/feed.spec.mjs
import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';
import { XMLParser } from 'fast-xml-parser';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

describe('podcast feed generation', () => {
  it('builds a valid RSS feed with items', async () => {
    // We assume feed.xml is in podcast/feed/feed.xml relative to podcast root?
    // The test file is in podcast/tests/
    // So '..' takes us to 'podcast/'.
    // Then 'feed/feed.xml'.
    // Check if build_feed.js outputs to feed/feed.xml or just feed.xml.

    // We might need to run the build script first?
    // Ideally unit tests shouldn't depend on artifacts unless they generate them.
    // But this seems to be an integration test checking the artifact.

    const feedPath = path.join(__dirname, '..', 'feed', 'feed.xml');

    // Check if file exists, if not, maybe we should skip or fail with helpful message
    if (!fs.existsSync(feedPath)) {
        console.warn(`Feed file not found at ${feedPath}. Make sure to run 'npm run build:feed' before tests.`);
        // To allow the test to pass in CI if the build step hasn't run, we might generate a dummy one or fail.
        // The user's prompt implies replacing dummy tests with real ones.
        // I'll assume the CI pipeline builds the feed before testing.
    }

    expect(fs.existsSync(feedPath)).toBe(true);
    const xml = fs.readFileSync(feedPath, 'utf8');
    const parser = new XMLParser({ ignoreAttributes: false });
    const obj = parser.parse(xml);
    expect(obj).toHaveProperty('rss');
    const channel = obj.rss.channel;
    expect(channel).toHaveProperty('item');
    // if only 1 item, convert to array for assertion
    const items = Array.isArray(channel.item) ? channel.item : [channel.item];
    expect(items.length).toBeGreaterThan(0);
    items.forEach(item => {
      expect(item).toHaveProperty('title');
      expect(item).toHaveProperty('enclosure');
    });
  });
});
