'use client'

import { XCircle, ArrowLeft, MessageCircle, HelpCircle } from 'lucide-react'

export default function PurchaseCancelPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 flex items-center justify-center p-6">
      <div className="max-w-xl w-full text-center">
        {/* Cancel Animation */}
        <div className="inline-flex items-center justify-center w-24 h-24 bg-orange-500 rounded-full mb-6">
          <XCircle className="w-12 h-12 text-white" />
        </div>
        
        <h1 className="text-4xl font-bold text-white mb-4">
          Purchase Cancelled
        </h1>
        
        <p className="text-xl text-gray-300 mb-8">
          No worries! Your payment was not processed.
        </p>

        {/* Reasons Section */}
        <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-8 mb-8 text-left">
          <h2 className="text-xl font-bold text-white mb-6 text-center">
            Common Reasons for Cancellation
          </h2>

          <div className="space-y-4">
            <div className="flex items-start gap-4">
              <div className="w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center flex-shrink-0">
                <HelpCircle className="w-4 h-4 text-white" />
              </div>
              <div>
                <h3 className="text-white font-semibold mb-1">Need More Information?</h3>
                <p className="text-gray-400 text-sm">
                  Want to learn more about our AI app development process before purchasing?
                </p>
              </div>
            </div>

            <div className="flex items-start gap-4">
              <div className="w-8 h-8 bg-green-600 rounded-full flex items-center justify-center flex-shrink-0">
                <MessageCircle className="w-4 h-4 text-white" />
              </div>
              <div>
                <h3 className="text-white font-semibold mb-1">Questions About Plans?</h3>
                <p className="text-gray-400 text-sm">
                  Not sure which plan is right for you? Our team can help you choose.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Incentive */}
        <div className="bg-gradient-to-r from-purple-900/50 to-blue-900/50 backdrop-blur rounded-2xl p-6 mb-8">
          <h3 className="text-lg font-bold text-white mb-2">
            🎁 Special Offer for Coming Back
          </h3>
          <p className="text-gray-300 text-sm mb-4">
            Use code <span className="font-mono bg-purple-600 px-2 py-1 rounded">COMEBACK20</span> for 20% off your next purchase
          </p>
          <p className="text-xs text-gray-400">
            Valid for 48 hours • First-time customers only
          </p>
        </div>

        {/* Action Buttons */}
        <div className="space-y-4">
          <button
            onClick={() => window.location.href = '/'}
            className="w-full bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-bold py-4 px-6 rounded-xl transition-all transform hover:scale-105 flex items-center justify-center gap-2"
          >
            <ArrowLeft className="w-5 h-5" />
            <span>Try Again with 20% Off</span>
          </button>

          <div className="grid grid-cols-2 gap-4">
            <button
              onClick={() => window.location.href = '/demo'}
              className="px-6 py-3 bg-slate-700 hover:bg-slate-600 text-white font-semibold rounded-xl transition-colors"
            >
              View Demo
            </button>

            <button
              onClick={() => window.location.href = '/contact'}
              className="px-6 py-3 bg-slate-700 hover:bg-slate-600 text-white font-semibold rounded-xl transition-colors"
            >
              Contact Us
            </button>
          </div>
        </div>

        {/* Testimonial */}
        <div className="mt-8 p-4 bg-slate-800/30 rounded-lg">
          <p className="text-gray-400 text-sm italic mb-2">
            "I was hesitant at first, but the 24-hour sprint really delivered. My AI app was live and generating revenue within days!"
          </p>
          <p className="text-purple-400 text-sm font-semibold">
            — Sarah Chen, Startup Founder
          </p>
        </div>

        {/* Footer */}
        <div className="text-center mt-8">
          <p className="text-gray-500 text-xs">
            Questions? Contact us at{' '}
            <a href="mailto:support@aicanfly.com" className="text-purple-400 hover:text-purple-300">
              support@aicanfly.com
            </a>
          </p>
        </div>
      </div>
    </div>
  )
}