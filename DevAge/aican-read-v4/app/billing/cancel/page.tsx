/**
 * Stripe Checkout Cancel Page
 * Part of H1/E1 Auth/Billing scaffolding
 */

import Link from "next/link";

export default function BillingCancelPage() {
  return (
    <div className="max-w-2xl mx-auto text-center py-12">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-slate-900 mb-2">
          Payment Cancelled
        </h1>
        <p className="text-slate-600">
          No charges were made. You can try again anytime.
        </p>
      </div>

      <div className="space-x-4">
        <Link
          href="/pricing"
          className="inline-block px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
        >
          View Pricing
        </Link>
        <Link
          href="/"
          className="inline-block px-6 py-3 bg-slate-200 text-slate-700 rounded-lg hover:bg-slate-300 transition"
        >
          Back to Home
        </Link>
      </div>
    </div>
  );
}

