'use client'

import { useEffect, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import { CheckCircle, Rocket, Clock, ArrowRight } from 'lucide-react'

export default function PurchaseSuccessPage() {
  const searchParams = useSearchParams()
  const sessionId = searchParams.get('session_id')
  const plan = searchParams.get('plan')
  const [timeRemaining, setTimeRemaining] = useState(24 * 60 * 60) // 24 hours in seconds

  useEffect(() => {
    // Countdown timer for sprint
    const interval = setInterval(() => {
      setTimeRemaining(prev => Math.max(0, prev - 1))
    }, 1000)

    return () => clearInterval(interval)
  }, [])

  const formatTime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    const secs = seconds % 60
    return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
  }

  const planNames = {
    starter: 'Starter Sprint',
    professional: 'Professional',
    enterprise: 'Enterprise'
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 flex items-center justify-center p-6">
      <div className="max-w-2xl w-full">
        {/* Success Animation */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-24 h-24 bg-green-500 rounded-full mb-6 animate-bounce">
            <CheckCircle className="w-12 h-12 text-white" />
          </div>
          
          <h1 className="text-4xl font-bold text-white mb-4">
            🎉 Payment Successful!
          </h1>
          
          <p className="text-xl text-gray-300 mb-6">
            Your {planNames[plan as keyof typeof planNames] || 'Sprint'} is starting now
          </p>
        </div>

        {/* Sprint Timer */}
        <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-8 mb-8">
          <div className="text-center">
            <h2 className="text-2xl font-bold text-white mb-4 flex items-center justify-center gap-2">
              <Clock className="w-8 h-8 text-purple-400" />
              Your 24-Hour Sprint Timer
            </h2>
            
            <div className="text-6xl font-mono font-bold text-white mb-4">
              {formatTime(timeRemaining)}
            </div>
            
            <p className="text-gray-400 mb-6">
              Time remaining to build your AI-powered app
            </p>

            <div className="bg-gradient-to-r from-green-600 to-blue-600 rounded-full h-4 w-full mb-4">
              <div className="bg-purple-500 h-full rounded-full animate-pulse" style={{ width: '5%' }}></div>
            </div>
            
            <p className="text-sm text-gray-400">
              Sprint Progress: Just Started!
            </p>
          </div>
        </div>

        {/* Next Steps */}
        <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-8 mb-8">
          <h3 className="text-xl font-bold text-white mb-6 flex items-center gap-2">
            <Rocket className="w-6 h-6 text-purple-400" />
            What Happens Next
          </h3>

          <div className="space-y-4">
            <div className="flex items-start gap-4">
              <div className="w-8 h-8 bg-purple-600 rounded-full flex items-center justify-center flex-shrink-0">
                <span className="text-white font-bold">1</span>
              </div>
              <div>
                <h4 className="text-white font-semibold mb-1">AI Analysis Starting</h4>
                <p className="text-gray-400">Our AI agents are analyzing your requirements and preparing your development environment</p>
              </div>
            </div>

            <div className="flex items-start gap-4">
              <div className="w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center flex-shrink-0">
                <span className="text-white font-bold">2</span>
              </div>
              <div>
                <h4 className="text-white font-semibold mb-1">Sprint Dashboard</h4>
                <p className="text-gray-400">Access your personalized sprint dashboard to track progress and make adjustments</p>
              </div>
            </div>

            <div className="flex items-start gap-4">
              <div className="w-8 h-8 bg-green-600 rounded-full flex items-center justify-center flex-shrink-0">
                <span className="text-white font-bold">3</span>
              </div>
              <div>
                <h4 className="text-white font-semibold mb-1">App Generation</h4>
                <p className="text-gray-400">Watch as your AI-powered app comes to life through our orchestrated workflow</p>
              </div>
            </div>
          </div>
        </div>

        {/* Order Details */}
        <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-8 mb-8">
          <h3 className="text-xl font-bold text-white mb-4">Order Details</h3>
          <div className="space-y-2 text-gray-300">
            <div className="flex justify-between">
              <span>Plan:</span>
              <span className="font-semibold text-white">{planNames[plan as keyof typeof planNames] || 'Sprint'}</span>
            </div>
            <div className="flex justify-between">
              <span>Session ID:</span>
              <span className="font-mono text-sm">{sessionId?.slice(0, 20)}...</span>
            </div>
            <div className="flex justify-between">
              <span>Started:</span>
              <span>{new Date().toLocaleString()}</span>
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex gap-4">
          <button
            onClick={() => window.location.href = '/?sprint=active'}
            className="flex-1 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-bold py-4 px-6 rounded-xl transition-all transform hover:scale-105 flex items-center justify-center gap-2"
          >
            <span>Go to Sprint Dashboard</span>
            <ArrowRight className="w-5 h-5" />
          </button>

          <button
            onClick={() => window.location.href = '/support'}
            className="px-6 py-4 bg-slate-700 hover:bg-slate-600 text-white font-semibold rounded-xl transition-colors"
          >
            Get Support
          </button>
        </div>

        {/* Footer */}
        <div className="text-center mt-8">
          <p className="text-gray-400 text-sm">
            Need help? Contact our support team at{' '}
            <a href="mailto:support@aicanfly.com" className="text-purple-400 hover:text-purple-300">
              support@aicanfly.com
            </a>
          </p>
        </div>
      </div>
    </div>
  )
}