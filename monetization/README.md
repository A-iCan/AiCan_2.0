# AI DevForce - Landing Page

**Product:** AI-Powered Development Acceleration Platform
**Tech Stack:** Next.js 14, Tailwind CSS, Stripe, Vercel

## Quick Start

```bash
# Install dependencies
npm install

# Set up environment variables
cp .env.local.example .env.local
# Edit .env.local with your Stripe keys

# Run development server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) to view the landing page.

## Stripe Setup

1. Create Stripe account at https://stripe.com
2. Get API keys from https://dashboard.stripe.com/apikeys
3. Create 3 subscription products:
   - **Starter:** $49/month (5 AI tasks/day)
   - **Pro:** $199/month (50 AI tasks/day)
   - **Enterprise:** $999/month (300 AI tasks/day)
4. Copy Price IDs to `.env.local`

## Deploy to Vercel

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel --prod
```

Configure environment variables in Vercel dashboard:
- STRIPE_SECRET_KEY
- NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY
- NEXT_PUBLIC_STARTER_PRICE_ID
- NEXT_PUBLIC_PRO_PRICE_ID
- NEXT_PUBLIC_ENTERPRISE_PRICE_ID

## Features

- ✅ Responsive landing page with hero section
- ✅ Feature showcase (5 key features)
- ✅ 3-tier pricing display
- ✅ Social proof section
- ✅ Stripe checkout integration (ready for price IDs)
- ✅ Vercel deployment configuration

## Next Steps

1. Set up Stripe products and get price IDs
2. Configure environment variables
3. Test checkout flow
4. Deploy to production
5. Connect custom domain (optional)
