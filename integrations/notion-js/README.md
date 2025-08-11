# Notion JavaScript SDK Starter (AiCan_2.0)

This is a minimal Node.js starter to verify your Notion integration works, retrieve a database, or list recent pages accessible to your integration.

## Prerequisites
- Node.js 16+ installed (18+ recommended)
- A Notion internal integration and token
  - Guide: https://developers.notion.com/docs/create-a-notion-integration
- Share any page/database you want to access with your integration in Notion (top-right "Share" → invite your integration)

## Setup

1. Install dependencies:
   ```bash
   cd integrations/notion-js
   npm install
   ```

2. Configure environment:
   - Copy `.env.example` to `.env`
   - Paste your `NOTION_TOKEN`.
   - Optionally set `NOTION_DATABASE_ID` to retrieve a specific database on run.

3. Run:
   ```bash
   npm start
   ```

## Examples
- Query a database (replace property names to match your DB):
  ```js
  const pages = await notion.databases.query({
    database_id: process.env.NOTION_DATABASE_ID,
    filter: { property: 'Status', select: { equals: 'Todo' } },
    sorts: [{ property: 'Last edited time', direction: 'descending' }],
  });
  console.log(pages.results);
  ```
- Create a page in a database:
  ```js
  const created = await notion.pages.create({
    parent: { database_id: process.env.NOTION_DATABASE_ID },
    properties: {
      Name: { title: [{ text: { content: 'New task' } }] },
      Status: { select: { name: 'Todo' } },
    },
  });
  console.log(created.id);
  ```

## Notes
- If you set `NOTION_DATABASE_ID` and get a permissions error, make sure that database is shared with your integration in Notion.
- Database ID: open the database as a full page and copy the ID from the URL.

## References
- Notion SDK: https://github.com/makenotion/notion-sdk-js
- API docs: https://developers.notion.com/