# BSX API Endpoint

Co-located backend API for Binh Xap Sam (Chinese Poker) card arrangement.

## Endpoint

```
POST /api/bsx
```

## Request Schema

```typescript
{
  cards: string[];         // Array of card strings (min 3), e.g., ["AS", "KH", "QD"]
  manualCards?: string[];  // Optional manual cards to include (default: [])
  variant?: "13" | "16" | "17";  // Card variant (default: "13")
}
```

### Card Format
- Cards must be in format: `[Rank][Suit]`
- Ranks: `2-9`, `T` (10), `J`, `Q`, `K`, `A`
- Suits: `C` (Clubs), `D` (Diamonds), `H` (Hearts), `S` (Spades)
- Case insensitive (normalized to uppercase)

## Response

### Success Response
```typescript
{
  ok: true,
  arrangement: {
    top: string[];      // 3 cards
    middle: string[];   // 5 cards
    bottom: string[];   // 5 cards
    extra?: string[];   // 3-4 cards (for variant 16/17)
  }
}
```

### Error Response
```typescript
{
  ok: false,
  error: string;        // Error type
  issues?: ZodIssue[];  // Validation issues (if applicable)
}
```

## Error Types
- `method_not_allowed` - Only POST requests are allowed
- `invalid_request` - Request validation failed
- `internal_error` - Server error

## Examples

### Basic 13-card hand
```bash
curl -X POST https://your-domain.vercel.app/api/bsx \
  -H "Content-Type: application/json" \
  -d '{
    "cards": ["AS","KS","QS","JS","TS","9S","8S","7S","6S","5S","4S","3S","2S"],
    "variant": "13"
  }'
```

### With manual cards
```bash
curl -X POST https://your-domain.vercel.app/api/bsx \
  -H "Content-Type: application/json" \
  -d '{
    "cards": ["AS","KS","QS","JS","TS","9S","8S","7S","6S","5S","4S","3S","2S"],
    "manualCards": ["AH","KH"],
    "variant": "13"
  }'
```

### TypeScript Client Usage

```typescript
import { analyze } from '@/utils/bsxApi';

// Basic usage
const arrangement = await analyze(
  ["AS", "KS", "QS", "JS", "TS", "9S", "8S", "7S", "6S", "5S", "4S", "3S", "2S"]
);

console.log(arrangement.top);    // ["AS", "KS", "QS"]
console.log(arrangement.middle); // ["JS", "TS", "9S", "8S", "7S"]
console.log(arrangement.bottom); // ["6S", "5S", "4S", "3S", "2S"]

// With manual cards and variant
const arrangement17 = await analyze(
  [...cards],
  ["AH", "KH"],
  "17"
);
```

## Features

- **Null-safe**: All responses include safe defaults for missing data
- **Validation**: Zod schema validation for robust input handling
- **Normalization**: Automatic uppercase normalization of card strings
- **Deduplication**: Automatic removal of duplicate cards
- **Fast**: Minimal processing for quick responses
- **Type-safe**: Full TypeScript support

## Configuration

The endpoint is configured in `vercel.json`:

```json
{
  "functions": {
    "api/bsx/route.ts": {
      "memory": 512,
      "maxDuration": 10
    }
  }
}
```

## Testing

Run the test suite:

```bash
npm test -- --testPathPattern=route.test.ts
```

Test coverage: 91% statements, 64% branches

## Production Deployment

This endpoint is production-ready with:
- Proper error handling
- Request validation
- Null-safe response structure
- Comprehensive test coverage
- Performance limits (512MB memory, 10s timeout)
