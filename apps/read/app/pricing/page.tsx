'use client';

/**
 * Pricing Page for AiCan Studio
 *
 * Displays monetization tiers and initiates checkout flow.
 * Aligned with H1/E1 experiment - YouTube Creator Accelerator as flagship.
 *
 * Pricing source: monetization/PRICING_TIERS.yaml
 * Related: Issue #216 (Team Bus), P1 Auth/Billing Scaffold
 */

import React, { useState } from 'react';

/**
 * Tier data aligned with monetization/PRICING_TIERS.yaml
 * TODO (P1): Load from YAML file or API endpoint
 */
const PRICING_TIERS = {
  creator: {
    sku: 'AICAN-YT-CREATOR-PRO',
    name: 'YouTube Creator Accelerator',
    flagship: true,
    monthly_price: 29,
    annual_price: 290,
    description: 'All-in-one agent for YouTube optimization, scheduling, and growth analytics',
    elevator_pitch: 'Your personal AI co-creator for YouTube—optimize faster, post smarter, grow bigger',
    features: [
      'AI-optimized thumbnails per YouTube trends',
      '5 SEO-ranked title options per video',
      'Best-time posting per audience',
      'Channel + video level analytics',
      'Up to 30 videos per month',
      '50,000 API calls/month',
    ],
    cta: 'Generate 3 optimized video posts free',
    target: 'Perfect for creators with 50K-500K subs',
  },
  pro: {
    sku: 'AICAN-TEAM-AUTONOMY',
    name: 'Team Autonomy',
    flagship: false,
    monthly_price: 99,
    annual_price: 990,
    description: 'Multi-agent orchestration + team coordination + production guardrails',
    elevator_pitch: 'Agent orchestration for teams—safe, measurable, scalable',
    features: [
      'Multi-agent orchestration (Bus v3)',
      'AiDSM policy checks & guardrails',
      'Real-time agent health dashboards',
      'H/E experiment runner',
      'Up to 5 autonomous agents',
      '50 deployments per month',
      '250,000 API calls/month',
      'Email support (24h response)',
    ],
    cta: 'Run your first multi-agent experiment free',
    target: 'For content studios & AI teams (2-5 members)',
  },
};

type BillingPeriod = 'monthly' | 'annual';

export default function PricingPage() {
  const [selectedTier, setSelectedTier] = useState<'creator' | 'pro' | null>(null);
  const [billingPeriod, setBillingPeriod] = useState<BillingPeriod>('monthly');
  const [isLoading, setIsLoading] = useState(false);

  const handleCheckout = async (tier: 'creator' | 'pro') => {
    setSelectedTier(tier);
    setIsLoading(true);

    try {
      const response = await fetch('/api/billing/create-session', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          tier,
          billingPeriod,
          successUrl: `${window.location.origin}/success`,
          cancelUrl: `${window.location.origin}/pricing`,
        }),
      });

      const data = await response.json();

      if (data.success && data.checkoutUrl) {
        // TODO (P1): Redirect to actual checkout URL
        console.log('Checkout URL:', data.checkoutUrl);
        alert(`STUB: Would redirect to checkout\n\nTier: ${tier}\nPeriod: ${billingPeriod}\nURL: ${data.checkoutUrl}`);
      } else {
        console.error('Checkout failed:', data.error);
        alert('Checkout failed: ' + (data.error || 'Unknown error'));
      }
    } catch (error) {
      console.error('Checkout request failed:', error);
      alert('Failed to initiate checkout. Please try again.');
    } finally {
      setIsLoading(false);
      setSelectedTier(null);
    }
  };

  const getPrice = (tier: 'creator' | 'pro') => {
    const tierData = PRICING_TIERS[tier];
    return billingPeriod === 'monthly' ? tierData.monthly_price : tierData.annual_price;
  };

  const getSavings = (tier: 'creator' | 'pro') => {
    const tierData = PRICING_TIERS[tier];
    const monthlyTotal = tierData.monthly_price * 12;
    const annualPrice = tierData.annual_price;
    const savings = monthlyTotal - annualPrice;
    const savingsPercent = Math.round((savings / monthlyTotal) * 100);
    return { savings, savingsPercent };
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-50 to-white py-12 px-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-gray-900 mb-4">
            AiCan Studio Pricing
          </h1>
          <p className="text-xl text-gray-600 mb-8">
            Choose the plan that fits your content creation needs
          </p>

          {/* Billing Period Toggle */}
          <div className="inline-flex items-center bg-gray-100 rounded-lg p-1">
            <button
              onClick={() => setBillingPeriod('monthly')}
              className={`px-6 py-2 rounded-md transition-all ${
                billingPeriod === 'monthly'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600'
              }`}
            >
              Monthly
            </button>
            <button
              onClick={() => setBillingPeriod('annual')}
              className={`px-6 py-2 rounded-md transition-all ${
                billingPeriod === 'annual'
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-600'
              }`}
            >
              Annual
              <span className="ml-2 text-sm text-green-600 font-semibold">
                Save {getSavings('creator').savingsPercent}%
              </span>
            </button>
          </div>
        </div>

        {/* Pricing Cards */}
        <div className="grid md:grid-cols-2 gap-8 max-w-5xl mx-auto">
          {/* Creator Tier (Flagship) */}
          <div className="relative bg-white rounded-2xl shadow-xl border-2 border-blue-500 overflow-hidden">
            {PRICING_TIERS.creator.flagship && (
              <div className="bg-blue-500 text-white text-center py-2 font-semibold">
                FLAGSHIP - Most Popular
              </div>
            )}
            <div className="p-8">
              <h2 className="text-2xl font-bold text-gray-900 mb-2">
                {PRICING_TIERS.creator.name}
              </h2>
              <p className="text-gray-600 mb-4">{PRICING_TIERS.creator.elevator_pitch}</p>
              <p className="text-sm text-gray-500 mb-6">{PRICING_TIERS.creator.target}</p>

              <div className="mb-6">
                <div className="flex items-baseline">
                  <span className="text-5xl font-bold text-gray-900">
                    ${getPrice('creator')}
                  </span>
                  <span className="text-gray-600 ml-2">
                    /{billingPeriod === 'monthly' ? 'month' : 'year'}
                  </span>
                </div>
                {billingPeriod === 'annual' && (
                  <p className="text-sm text-green-600 mt-2">
                    Save ${getSavings('creator').savings}/year
                  </p>
                )}
              </div>

              <ul className="space-y-3 mb-8">
                {PRICING_TIERS.creator.features.map((feature, index) => (
                  <li key={index} className="flex items-start">
                    <svg className="w-5 h-5 text-green-500 mr-2 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                    <span className="text-gray-700">{feature}</span>
                  </li>
                ))}
              </ul>

              <button
                onClick={() => handleCheckout('creator')}
                disabled={isLoading && selectedTier === 'creator'}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isLoading && selectedTier === 'creator' ? 'Processing...' : PRICING_TIERS.creator.cta}
              </button>
            </div>
          </div>

          {/* Pro Tier */}
          <div className="bg-white rounded-2xl shadow-lg border border-gray-200 overflow-hidden">
            <div className="p-8">
              <h2 className="text-2xl font-bold text-gray-900 mb-2">
                {PRICING_TIERS.pro.name}
              </h2>
              <p className="text-gray-600 mb-4">{PRICING_TIERS.pro.elevator_pitch}</p>
              <p className="text-sm text-gray-500 mb-6">{PRICING_TIERS.pro.target}</p>

              <div className="mb-6">
                <div className="flex items-baseline">
                  <span className="text-5xl font-bold text-gray-900">
                    ${getPrice('pro')}
                  </span>
                  <span className="text-gray-600 ml-2">
                    /{billingPeriod === 'monthly' ? 'month' : 'year'}
                  </span>
                </div>
                {billingPeriod === 'annual' && (
                  <p className="text-sm text-green-600 mt-2">
                    Save ${getSavings('pro').savings}/year
                  </p>
                )}
              </div>

              <ul className="space-y-3 mb-8">
                {PRICING_TIERS.pro.features.map((feature, index) => (
                  <li key={index} className="flex items-start">
                    <svg className="w-5 h-5 text-green-500 mr-2 flex-shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                    <span className="text-gray-700">{feature}</span>
                  </li>
                ))}
              </ul>

              <button
                onClick={() => handleCheckout('pro')}
                disabled={isLoading && selectedTier === 'pro'}
                className="w-full bg-gray-900 hover:bg-gray-800 text-white font-semibold py-3 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isLoading && selectedTier === 'pro' ? 'Processing...' : PRICING_TIERS.pro.cta}
              </button>
            </div>
          </div>
        </div>

        {/* Footer Note */}
        <div className="mt-12 text-center text-sm text-gray-500">
          <p>All plans include a 7-day free trial. Cancel anytime.</p>
          <p className="mt-2">
            Pricing aligned with{' '}
            <a href="https://github.com/A-iCan/AiCan_2.0/issues/216" className="text-blue-600 hover:underline">
              Issue #216
            </a>
            {' '}(Team Bus) and monetization/PRICING_TIERS.yaml
          </p>
        </div>
      </div>
    </div>
  );
}
