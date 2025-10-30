# AiCan Telemetry Package

Lightweight event emitter for impression, engagement, and monetization tracking. Designed for bandit learning and pLTV optimization.

## Features

- 📊 **Event Schemas**: JSON Schema validation for impression, engagement, monetization events
- 🚀 **Auto-batching**: Buffered emission with configurable flush intervals
- 🔄 **Retry Logic**: Automatic retry on network failures
- 🎯 **Correlation Tracking**: Built-in correlation ID generation
- 💾 **Pluggable Storage**: Redis, KV, or HTTP endpoint

## Installation

```bash
# In monorepo (future)
npm install @aican/telemetry

# Current (local path)
import { TelemetryEmitter } from '../../packages/telemetry/emitter.mjs';
```

## Quick Start

```javascript
import { getEmitter } from '@aican/telemetry';

// Initialize (singleton)
const telemetry = getEmitter({
  endpoint: 'https://your-telemetry-service.com/events',
  bufferSize: 100,
  flushInterval: 5000
});

// Emit impression event
await telemetry.impression({
  videoId: 'abc123',
  experiment_id: 'title-mab-001',
  variant_id: 'titleA',
  context: {
    geo: 'US',
    device: 'mobile',
    lang: 'en'
  }
});

// Emit engagement event
await telemetry.engagement({
  videoId: 'abc123',
  event_type: 'watch_end',
  payload: {
    watch_time_s: 45.2,
    completion_rate: 0.85
  }
});

// Emit monetization event
await telemetry.monetization({
  videoId: 'abc123',
  revenue: 2.50,
  currency: 'USD'
});

// Flush and cleanup
await telemetry.close();
```

## Event Schemas

### Impression Event

Tracks when a variant is shown/selected.

```json
{
  "ts": "2025-10-29T10:00:00Z",
  "videoId": "abc123",
  "experiment_id": "title-mab-001",
  "variant_id": "titleA",
  "context": {
    "geo": "US",
    "device": "mobile",
    "lang": "en"
  },
  "correlation_id": "1730203200000-xkcd"
}
```

### Engagement Event

Tracks user interactions and watch metrics.

```json
{
  "ts": "2025-10-29T10:05:00Z",
  "videoId": "abc123",
  "event_type": "watch_end",
  "payload": {
    "position_s": 45.0,
    "watch_time_s": 45.2,
    "completion_rate": 0.85
  },
  "correlation_id": "1730203500000-abcd"
}
```

**Event Types:**
- `watch_start`: Video playback started
- `watch_progress`: Periodic progress updates
- `watch_end`: Video playback ended
- `comment`: User commented
- `like`: User liked
- `share`: User shared

### Monetization Event

Tracks revenue attribution.

```json
{
  "ts": "2025-10-29T23:59:59Z",
  "videoId": "abc123",
  "revenue": 2.50,
  "currency": "USD",
  "correlation_id": "1730246399000-rev"
}
```

## Configuration

```javascript
const telemetry = new TelemetryEmitter({
  // HTTP endpoint for event submission
  endpoint: process.env.TELEMETRY_ENDPOINT,
  
  // Buffer size before auto-flush (default: 100)
  bufferSize: 100,
  
  // Auto-flush interval in ms (default: 5000)
  flushInterval: 5000,
  
  // Enable/disable auto-flush (default: true)
  autoFlush: true
});
```

## Development Mode

If no endpoint is configured, events are logged to console:

```javascript
// No endpoint = dev mode
const telemetry = new TelemetryEmitter();

await telemetry.impression({ ... });
// [Telemetry] Events (no endpoint): 1
```

## Integration with Bandit

```javascript
import { pick, reward } from '../../tools/monetize/mb-bandit.mjs';
import { rewardComposite } from '../../tools/monetize/reward.mjs';
import { getEmitter } from '@aican/telemetry';

// 1. Select variant
const title = pick(['titleA', 'titleB', 'titleC']);

// 2. Emit impression
await getEmitter().impression({
  videoId: 'abc123',
  experiment_id: 'title-mab-001',
  variant_id: title
});

// 3. Later: collect metrics and update reward
const compositeReward = rewardComposite({
  watch_norm: 1.2,
  retention_norm: 1.1,
  ctr_norm: 1.05,
  sentiment_norm: 1.0,
  demonetization_risk: false
});

reward(title, compositeReward);
```

## Storage Backends

### HTTP Endpoint (Default)

```javascript
const telemetry = getEmitter({
  endpoint: 'https://api.example.com/events'
});
```

### Redis (Future)

```javascript
import Redis from 'ioredis';

const redis = new Redis();
const telemetry = getEmitter({
  storage: {
    type: 'redis',
    client: redis,
    key: 'aican:events'
  }
});
```

### Vercel KV (Future)

```javascript
import { kv } from '@vercel/kv';

const telemetry = getEmitter({
  storage: {
    type: 'kv',
    client: kv,
    key: 'aican:events'
  }
});
```

## API Reference

### `TelemetryEmitter`

#### Methods

- `impression(data)` - Emit impression event
- `engagement(data)` - Emit engagement event
- `monetization(data)` - Emit monetization event
- `emit(type, data)` - Generic emit function
- `flush()` - Manually flush buffered events
- `close()` - Cleanup and final flush

### `getEmitter(config?)`

Get or create singleton emitter instance.

### `emit(type, data)`

Convenience function using default emitter.

## Schema Validation

Event schema is defined in `event_schema.json` following JSON Schema Draft 7.

Validate events:

```javascript
import Ajv from 'ajv';
import schema from '@aican/telemetry/schema';

const ajv = new Ajv();
const validate = ajv.compile(schema.definitions.impression_event);

const valid = validate(event);
if (!valid) console.error(validate.errors);
```

## Testing

```bash
# Run example
node packages/telemetry/emitter.mjs

# Test with mock endpoint
TELEMETRY_ENDPOINT=http://localhost:3000/events node packages/telemetry/emitter.mjs
```

## Best Practices

1. **Use correlation IDs** to track event chains
2. **Batch events** for efficiency (auto-handled)
3. **Handle failures gracefully** (retry built-in)
4. **Normalize metrics** before computing rewards
5. **Monitor event volume** to avoid quota issues

## Roadmap

- [ ] Schema validation middleware
- [ ] Redis/KV storage backends
- [ ] Event sampling for high-volume scenarios
- [ ] Dashboard visualization
- [ ] Real-time stream processing

## License

MIT

---

**Part of AiCan Platform**  
Coordination ID: `cg-telemetry-2025-10-29`
