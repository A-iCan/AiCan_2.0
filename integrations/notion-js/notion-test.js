require('dotenv').config();
const { Client } = require('@notionhq/client');

const NOTION_TOKEN = process.env.NOTION_TOKEN;
const DATABASE_ID = process.env.NOTION_DATABASE_ID;

if (!NOTION_TOKEN) {
  console.error('Missing NOTION_TOKEN in your .env file. Copy .env.example to .env and fill in your token.');
  process.exit(1);
}

const notion = new Client({ auth: NOTION_TOKEN });

async function main() {
  try {
    // Confirm authentication
    const me = await notion.users.me();
    console.log('Authenticated as:', me.name || me.bot?.owner?.workspace_name || me.id);

    if (DATABASE_ID) {
      // If a database ID is provided, retrieve it
      const db = await notion.databases.retrieve({ database_id: DATABASE_ID });
      const title = (db.title && db.title[0] && db.title[0].plain_text) || '(untitled)';
      console.log('Retrieved database:', title);
      console.log(JSON.stringify(db, null, 2));
    } else {
      // Otherwise, do a basic search to show connectivity
      const search = await notion.search({
        query: '',
        sort: { direction: 'descending', timestamp: 'last_edited_time' },
        filter: { value: 'page', property: 'object' }
      });
      console.log(`Search complete. Recent pages accessible to this integration: ${search.results.length}`);
    }

    console.log('\nSetup looks good! If you provided NOTION_DATABASE_ID but got a permissions error, make sure you shared that database with your integration in Notion.');
  } catch (error) {
    handleError(error);
  }
}

function handleError(error) {
  if (error && typeof error === 'object') {
    const status = error.status || error.code || 'Unknown';
    console.error(`Notion API error (${status}):`);
    if (error.body) {
      console.error(JSON.stringify(error.body, null, 2));
    } else {
      console.error(error.message || error);
    }
  } else {
    console.error('Unexpected error:', error);
  }
  process.exit(1);
}

main();