/**
 * Stripe Checkout Success Page
 * Part of H1/E1 Auth/Billing scaffolding
 */

"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import Link from "next/link";

export default function BillingSuccessPage() {
  const searchParams = useSearchParams();
  const sessionId = searchParams.get("session_id");
  const [loading, setLoading] = useState(true);
  const [tier, setTier] = useState<string | null>(null);

  useEffect(() => {
    if (sessionId) {
      // Verify session and fetch tier from backend
      // TODO: Implement backend verification endpoint
      setLoading(false);
      setTier("creator"); // Placeholder
    }
  }, [sessionId]);

  if (loading) {
    return (
      <div className="max-w-2xl mx-auto text-center py-12">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
        <p className="mt-4 text-slate-600">Verifying your subscription...</p>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto text-center py-12">
      <div className="mb-8">
        <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <svg
            className="w-8 h-8 text-green-600"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M5 13l4 4L19 7"
            />
          </svg>
        </div>
        <h1 className="text-3xl font-bold text-slate-900 mb-2">
          Payment Successful!
        </h1>
        <p className="text-slate-600">
          Your {tier} subscription is now active.
        </p>
      </div>

      <div className="bg-slate-50 rounded-lg p-6 mb-6">
        <h2 className="text-lg font-semibold mb-2">What's Next?</h2>
        <ul className="text-left space-y-2 text-slate-700">
          <li>✅ Access to premium storybook features</li>
          <li>✅ Priority AI generation</li>
          <li>✅ Export in multiple formats (MP4, PDF)</li>
        </ul>
      </div>

      <div className="space-x-4">
        <Link
          href="/"
          className="inline-block px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
        >
          Start Creating
        </Link>
        <Link
          href="/dashboard"
          className="inline-block px-6 py-3 bg-slate-200 text-slate-700 rounded-lg hover:bg-slate-300 transition"
        >
          Go to Dashboard
        </Link>
      </div>
    </div>
  );
}

