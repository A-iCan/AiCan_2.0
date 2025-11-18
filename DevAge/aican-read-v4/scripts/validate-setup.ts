/**
 * Validation script for Auth/Billing setup
 * Part of H1/E1 Auth/Billing scaffolding
 */

import { config } from "dotenv";
import { resolve } from "path";

config({ path: resolve(process.cwd(), ".env.local") });

const requiredEnvVars = {
  clerk: [
    "NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY",
    "CLERK_SECRET_KEY",
  ],
  stripe: [
    "STRIPE_SECRET_KEY",
    "NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY",
    "STRIPE_PRICE_ID_CREATOR",
    "STRIPE_PRICE_ID_PRO",
    "STRIPE_PRICE_ID_ENTERPRISE",
  ],
};

function validateSetup() {
  const missing: string[] = [];
  const warnings: string[] = [];

  // Check Clerk
  for (const key of requiredEnvVars.clerk) {
    if (!process.env[key]) {
      missing.push(key);
    } else if (key.includes("PUBLISHABLE") && !process.env[key]?.startsWith("pk_")) {
      warnings.push(`${key} doesn't look like a valid Clerk publishable key`);
    } else if (key.includes("SECRET") && !process.env[key]?.startsWith("sk_")) {
      warnings.push(`${key} doesn't look like a valid Clerk secret key`);
    }
  }

  // Check Stripe
  for (const key of requiredEnvVars.stripe) {
    if (!process.env[key]) {
      missing.push(key);
    } else if (key.includes("STRIPE_SECRET") && !process.env[key]?.startsWith("sk_")) {
      warnings.push(`${key} doesn't look like a valid Stripe secret key`);
    } else if (key.includes("PUBLISHABLE") && !process.env[key]?.startsWith("pk_")) {
      warnings.push(`${key} doesn't look like a valid Stripe publishable key`);
    } else if (key.includes("PRICE_ID") && !process.env[key]?.startsWith("price_")) {
      warnings.push(`${key} doesn't look like a valid Stripe price ID`);
    }
  }

  // Report
  if (missing.length > 0) {
    console.error("❌ Missing required environment variables:");
    missing.forEach((key) => console.error(`   - ${key}`));
    console.error("\n💡 Copy .env.example to .env.local and fill in the values.");
    process.exit(1);
  }

  if (warnings.length > 0) {
    console.warn("⚠️  Warnings:");
    warnings.forEach((msg) => console.warn(`   - ${msg}`));
  }

  console.log("✅ All required environment variables are set!");
  console.log("\n📋 Next steps:");
  console.log("   1. Start dev server: npm run dev");
  console.log("   2. Test auth flow: Sign in via Clerk");
  console.log("   3. Test billing: Create checkout session");
  return 0;
}

if (require.main === module) {
  process.exit(validateSetup());
}

export { validateSetup };

