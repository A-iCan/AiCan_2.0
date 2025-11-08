Manual Trades → Notion (n8n Workflow)

Overview
- Adds a simple webhook in n8n that receives manual trade JSON and creates a page in your Notion Trades database.
- Uses Notion REST API (POST /v1/pages). Replace the placeholder API key header with your integration secret.

Files
- workflow: AiCan_2.0/n8n-deployment/manual-trades/notion_manual_trade_webhook.json

Setup
- Import the JSON into n8n (Workflows → Import from file).
- Open the HTTP Request node and set Authorization header:
  - Authorization: Bearer YOUR_NOTION_API_KEY
  - Notion-Version: 2022-06-28
  - Content-Type: application/json
- Confirm the Trades Database ID in the Set node payload:
  - parent.database_id: 2332363286f380a2a38be99d392490d1
- Activate the workflow.

Webhook
- Method: POST
- Path: /manual-trade (shown in the Webhook node after import)
- Example payload:
```
{
  "symbol": "AAPL",
  "side": "Buy",
  "qty": 10,
  "price": 205.35,
  "date": "2025-08-09",
  "notes": "Manual trade via webhook"
}
```

Test with curl (replace URL with your n8n public URL):
```
curl -X POST \
  https://your-n8n-host/webhook/manual-trade \
  -H 'Content-Type: application/json' \
  -d '{
    "symbol":"AAPL",
    "side":"Buy",
    "qty":10,
    "price":205.35,
    "date":"2025-08-09",
    "notes":"Manual trade via webhook"
  }'
```

Notes
- Property names/types assumed in the Trades DB:
  - Name (title), Symbol (rich_text), Side (select: Buy/Sell), Quantity (number), Price (number), Date (date), Notes (rich_text)
- Adjust the Set node payload if your property names differ.

