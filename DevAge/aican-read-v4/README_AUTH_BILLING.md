# Auth & Billing Setup Guide (H1/E1)

This guide covers the setup and integration of Clerk Authentication and Stripe Billing for AiCan Studio.

## Prerequisites

- Node.js 18+ installed
- Clerk account (https://dashboard.clerk.com)
- Stripe account (https://dashboard.stripe.com)

## Installation

```bash
cd aican-read-v4
npm install
```

## Environment Configuration

1. Copy the example environment file:
   ```bash
   cp .env.example .env.local
   ```

2. **Clerk Setup**:
   - Go to https://dashboard.clerk.com
   - Create a new application or use existing
   - Copy `Publishable Key` → `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`
   - Copy `Secret Key` → `CLERK_SECRET_KEY`

3. **Stripe Setup**:
   - Go to https://dashboard.stripe.com/test/products
   - Create products for each tier:
     - **Creator**: $19/month (recurring)
     - **Pro**: $99/month (recurring)
     - **Enterprise**: $499/month (recurring)
   - Copy Price IDs → `STRIPE_PRICE_ID_CREATOR`, `STRIPE_PRICE_ID_PRO`, `STRIPE_PRICE_ID_ENTERPRISE`
   - Copy `Secret Key` → `STRIPE_SECRET_KEY`
   - Copy `Publishable Key` → `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY`

4. Update `.env.local` with all keys

## Architecture

### Auth Flow
1. User signs in via Clerk (handled by `AuthWrapper`)
2. `AuthWrapper` fetches user tier from backend API (TODO: implement)
3. Tier-based access control enforced via `requiredTier` prop

### Billing Flow
1. User clicks "Upgrade" → calls `/api/billing/create-checkout-session`
2. Stripe Checkout Session created with tier metadata
3. User completes payment → redirected to `/billing/success`
4. Webhook handler (TODO: implement) updates user tier in database

## Usage Examples

### Protect a Route
```tsx
import { AuthWrapper } from '@/components/AuthWrapper';

export default function PremiumPage() {
  return (
    <AuthWrapper requireAuth requiredTier="creator">
      <div>Premium content here</div>
    </AuthWrapper>
  );
}
```

### Create Checkout Session
```typescript
const response = await fetch('/api/billing/create-checkout-session', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    tier: 'creator',
    userId: user.id,
    email: user.email,
  }),
});

const { url } = await response.json();
window.location.href = url; // Redirect to Stripe Checkout
```

## Testing

### Test Auth
1. Start dev server: `npm run dev`
2. Navigate to any page
3. Sign in via Clerk
4. Verify `AuthWrapper` loads user tier

### Test Billing (Stripe Test Mode)
1. Use test card: `4242 4242 4242 4242`
2. Any future expiry date
3. Any CVC
4. Complete checkout
5. Verify redirect to `/billing/success`

## Next Steps (TODO)

1. **Backend API**: Implement `/api/user/tier` endpoint to fetch user tier
2. **Stripe Webhook**: Implement `/api/webhooks/stripe` to handle subscription events
3. **Database**: Store user tiers and subscription status
4. **Tier Enforcement**: Add tier checks to premium features (MP4 export, etc.)

## H1/E1 Experiment Metrics

- **Baseline**: Time-to-paid-feature deployment (current: >1 week)
- **Target**: <3 days after Auth/Billing scaffolding
- **Measurement**: Track PR merge → production deployment time

## Support

For issues, see:
- Clerk Docs: https://clerk.com/docs
- Stripe Docs: https://stripe.com/docs
- Team Bus: Issue #216

