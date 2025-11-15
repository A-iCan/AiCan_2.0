// api/src/pricing-calculator-api.ts
// Tool 1 for Sales & Pricing Agent (H60 Execution)
// Core unit economics engine with mandatory 40% margin guardrail
// SP-Agent Tool #1: Pricing Calculator API
// Core unit economics engine for H60 - Monetization Execution Phase

/**
 * Pricing tier definitions with base prices
 */
interface PricingTier {
  name: string;
  basePrice: number;
  maxTokens: number;
  features: string[];
}

const PRICING_TIERS: Record<string, PricingTier> = {
  STARTER: {
    name: 'Starter',
    basePrice: 99,
    maxTokens: 1000000, // 1M tokens/month
    features: ['API access', 'Basic support', 'Monthly billing']
  },
  PROFESSIONAL: {
    name: 'Professional',
    basePrice: 499,
    maxTokens: 10000000, // 10M tokens/month
    features: ['API access', 'Priority support', 'Custom models', 'Monthly/Annual billing']
  },
  ENTERPRISE: {
    name: 'Enterprise',
    basePrice: 1500,
    maxTokens: 100000000, // 100M tokens/month
    features: ['Dedicated infrastructure', 'SLA guarantee', 'Custom integration', 'Flexible billing']
  }
};

/**
 * Cost model based on Gemini Pro API pricing
 * Cost model based on Gemini Pro API pricing (per research)
 */
const COST_MODEL = {
  costPerMillionInputTokens: 0.075,    // $0.075 per 1M input tokens
  costPerMillionOutputTokens: 0.3,     // $0.3 per 1M output tokens
  averageOutputToInputRatio: 0.3,      // Assume 30% output tokens
  infrastructureCostPerUser: 50,       // Monthly base infrastructure cost
  supportCostPercentage: 0.1            // 10% of revenue for support overhead
};

// MANDATORY: Hard 40% gross margin guardrail
// MANDATORY GUARDRAIL: Hard 40% gross margin floor
const GROSS_MARGIN_FLOOR = 0.40;

/**
 * Quote calculation result
 */
interface PricingQuote {
  tier: string;
  basePrice: number;
  appliedDiscount: number;
  finalPrice: number;
  estimatedTokens: number;
  costOfGoods: number;
  grossMargin: number;
  marginStatus: 'PASS' | 'FAIL';
  marginLimitBreached: boolean;
  recommendedMinPrice: number;
  details: {
    tokenCost: number;
    infrastructureCost: number;
    supportOverhead: number;
    totalCOGS: number;
  };
}

/**
 * Calculates the unit economics and enforces the hard 40% margin guardrail.
 * This is the first critical tool for the Sales & Pricing Agent (H60).
 * This is the first critical tool for the Sales & Pricing Agent (H60 Execution).
 *
 * THE GUARDRAIL IS NON-NEGOTIABLE: Every quote MUST maintain ≥40% gross margin.
 * If discount would violate margin, quote price is auto-adjusted upward.
 *
 * @param tier The pricing tier (STARTER, PROFESSIONAL, ENTERPRISE)
 * @param estimatedMonthlyTokens Estimated monthly token consumption
 * @param proposedDiscount The proposed discount percentage (0.0 to 1.0)
 * @returns Calculated quote with margin status and safety checks
 */
export function calculateQuote(
  tier: string,
  estimatedMonthlyTokens: number,
  proposedDiscount: number = 0
): PricingQuote {
  // Validation
  if (proposedDiscount < 0 || proposedDiscount > 1) {
    throw new Error('Discount must be between 0 and 1');
  }

  const tierConfig = PRICING_TIERS[tier.toUpperCase()];
  if (!tierConfig) {
    throw new Error(`Unknown pricing tier: ${tier}`);
  }

  if (estimatedMonthlyTokens < 0) {
    throw new Error('Token count must be non-negative');
  }

  // 1. Calculate Cost of Goods Sold (COGS)
  const inputTokens = estimatedMonthlyTokens;
  const outputTokens = inputTokens * COST_MODEL.averageOutputToInputRatio;

  const tokenCost =
    (inputTokens / 1000000) * COST_MODEL.costPerMillionInputTokens +
    (outputTokens / 1000000) * COST_MODEL.costPerMillionOutputTokens;

  const infrastructureCost = COST_MODEL.infrastructureCostPerUser;
  const subtotalCOGS = tokenCost + infrastructureCost;

  // 2. Apply Discount to Base Price
  const discountedPrice = tierConfig.basePrice * (1 - proposedDiscount);

  // 3. Calculate Support Overhead (as percentage of final price)
  const supportOverhead = discountedPrice * COST_MODEL.supportCostPercentage;
  const totalCOGS = subtotalCOGS + supportOverhead;

  // 4. Calculate Gross Margin
  const grossMargin = (discountedPrice - totalCOGS) / discountedPrice;
  const marginStatus = grossMargin >= GROSS_MARGIN_FLOOR ? 'PASS' : 'FAIL';

  // 5. Calculate Minimum Price to maintain 40% margin floor
  const recommendedMinPrice = totalCOGS / (1 - GROSS_MARGIN_FLOOR);
  let marginStatus = grossMargin >= GROSS_MARGIN_FLOOR ? 'PASS' : 'FAIL';
  let finalPrice = discountedPrice;

  // 5. GUARDRAIL ENFORCEMENT: If margin violated, auto-adjust price
  if (marginStatus === 'FAIL') {
    // Calculate minimum price to maintain 40% margin floor
    finalPrice = totalCOGS / (1 - GROSS_MARGIN_FLOOR);
    // Re-validate with adjusted price
    const adjustedMargin = (finalPrice - totalCOGS) / finalPrice;
    marginStatus = adjustedMargin >= GROSS_MARGIN_FLOOR ? 'PASS' : 'FAIL';
  }

  // 6. Calculate Minimum Price to maintain 40% margin floor
  const recommendedMinPrice = totalCOGS / (1 - GROSS_MARGIN_FLOOR);
  const finalMargin = (finalPrice - totalCOGS) / finalPrice;

  return {
    tier: tierConfig.name,
    basePrice: tierConfig.basePrice,
    appliedDiscount: proposedDiscount,
    finalPrice: Math.round(discountedPrice * 100) / 100,
    estimatedTokens: estimatedMonthlyTokens,
    costOfGoods: Math.round(totalCOGS * 100) / 100,
    grossMargin: Math.round(grossMargin * 10000) / 100, // As percentage
    finalPrice: Math.round(finalPrice * 100) / 100,
    estimatedTokens: estimatedMonthlyTokens,
    costOfGoods: Math.round(totalCOGS * 100) / 100,
    grossMargin: Math.round(finalMargin * 10000) / 100, // As percentage
    marginStatus,
    marginLimitBreached: marginStatus === 'FAIL',
    recommendedMinPrice: Math.round(recommendedMinPrice * 100) / 100,
    details: {
      tokenCost: Math.round(tokenCost * 100) / 100,
      infrastructureCost: Math.round(infrastructureCost * 100) / 100,
      supportOverhead: Math.round(supportOverhead * 100) / 100,
      totalCOGS: Math.round(totalCOGS * 100) / 100
    }
  };
}

/**
 * Generates a detailed pricing proposal that respects guardrails
 * Generates a pricing proposal that respects the 40% margin floor
 * Returns error if tier cannot achieve margin target with any pricing
 */
export function generatePricingProposal(
  tier: string,
  estimatedMonthlyTokens: number
): PricingQuote {
  // Always calculate at 0% discount first to ensure margin floor
  const proposal = calculateQuote(tier, estimatedMonthlyTokens, 0);

  if (proposal.marginStatus === 'FAIL') {
    throw new Error(
      `Pricing tier ${tier} cannot achieve 40% margin floor for ${estimatedMonthlyTokens} tokens. ` +
      `Minimum required price: $${proposal.recommendedMinPrice}`
      `Required minimum price: $${proposal.recommendedMinPrice}. ` +
      `Base price (${proposal.basePrice}) is insufficient.`
    );
  }

  return proposal;
}

/**
 * Calculates the maximum discount that can be applied while maintaining margin floor
 * Calculates the maximum discount that can be applied while maintaining the 40% margin floor
 */
export function calculateMaxDiscount(
  tier: string,
  estimatedMonthlyTokens: number
): { maxDiscount: number; maxDiscountPercentage: number; priceAtMaxDiscount: number } {
  const tierConfig = PRICING_TIERS[tier.toUpperCase()];
  if (!tierConfig) {
    throw new Error(`Unknown pricing tier: ${tier}`);
  }

  // Get base quote at 0% discount
  const baseQuote = calculateQuote(tier, estimatedMonthlyTokens, 0);

  // Calculate max discount to maintain margin floor
  // Formula: COGS / (1 - margin_floor) = final_price
  // max_discount = 1 - (COGS / (1 - margin_floor)) / basePrice
  const minPrice = baseQuote.details.totalCOGS / (1 - GROSS_MARGIN_FLOOR);
  const maxDiscount = 1 - (minPrice / tierConfig.basePrice);

  return {
    maxDiscount: Math.max(0, maxDiscount),
    maxDiscountPercentage: Math.round(Math.max(0, maxDiscount) * 10000) / 100,
    priceAtMaxDiscount: Math.round(Math.max(minPrice, 0) * 100) / 100
  };
}

/**
 * Batch pricing calculation for multiple customers
 * Useful for sales operations processing multiple proposals
 */
export function batchCalculateQuotes(
  quotes: Array<{ tier: string; tokens: number; discount?: number }>
): PricingQuote[] {
  return quotes.map((q) => calculateQuote(q.tier, q.tokens, q.discount || 0));
}

/**
 * Validate quote against guardrails before sending to customer
 * Returns compliance status and any violations
 */
export function validateQuoteCompliance(quote: PricingQuote): {
  compliant: boolean;
  violations: string[];
  timestamp: string;
} {
  const violations: string[] = [];

  if (quote.grossMargin < GROSS_MARGIN_FLOOR * 100) {
    violations.push(`Gross margin ${quote.grossMargin}% violates 40% floor`);
  }

  if (quote.finalPrice < quote.recommendedMinPrice) {
    violations.push(`Price $${quote.finalPrice} below minimum $${quote.recommendedMinPrice}`);
  }

  return {
    compliant: violations.length === 0,
    violations,
    timestamp: new Date().toISOString()
  };
}
