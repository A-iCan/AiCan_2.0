---
description: Signed health check then deploy (uses active kid)
allowed-tools: Bash
---
node ~/AiCan_2.0/scripts/s3-bus-pub.js '{"type":"health.check"}'
node ~/AiCan_2.0/scripts/s3-bus-pub.js '{"type":"deploy.vercel"}'
