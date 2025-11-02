'use client'

import { useState } from 'react'
import { CreditCard, Shield, Zap, Check, Star } from 'lucide-react'

interface PurchaseFlowProps {
  onPurchaseComplete?: (plan: string) => void
}

export function PurchaseFlow({ onPurchaseComplete }: PurchaseFlowProps) {
  const [selectedPlan, setSelectedPlan] = useState<string>('starter')
  const [isProcessing, setIsProcessing] = useState(false)
  const [showPayment, setShowPayment] = useState(false)

  const plans = [
    {
      id: 'starter',
      name: 'Starter Sprint',
      price: 29,
      description: 'Perfect for your first AI app',
      features: [
        '1 AI App Generation',
        '24-Hour Sprint Support',
        'Basic Templates',
        'Community Support',
        'Source Code Export'
      ],
      popular: false,
      color: 'purple'
    },
    {
      id: 'professional',
      name: 'Professional',
      price: 99,
      description: 'For serious app developers',
      features: [
        '5 AI App Generations',
        'Priority Sprint Queue',
        'Premium Templates',
        'Direct Chat Support',
        'Advanced AI Models',
        'Custom Integrations',
        'App Store Submission Guide'
      ],
      popular: true,
      color: 'green'
    },
    {
      id: 'enterprise',
      name: 'Enterprise',
      price: 299,
      description: 'For teams and businesses',
      features: [
        'Unlimited AI Apps',
        'Dedicated Sprint Manager',
        'White-label Options',
        'Phone Support',
        'Custom AI Training',
        'API Access',
        'Team Collaboration',
        'SLA Guarantee'
      ],
      popular: false,
      color: 'blue'
    }
  ]

  const handlePurchase = async () => {
    setIsProcessing(true)
    
    try {
      // Create checkout session
      const response = await fetch('/api/purchase/create-checkout', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          plan: selectedPlan,
          priceId: plans.find(p => p.id === selectedPlan)?.price
        })
      })

      const { checkoutUrl, sessionId } = await response.json()
      
      if (checkoutUrl) {
        // Redirect to Stripe Checkout
        window.location.href = checkoutUrl
      } else {
        setShowPayment(true)
      }
    } catch (error) {
      console.error('Purchase failed:', error)
      alert('Purchase failed. Please try again.')
    } finally {
      setIsProcessing(false)
    }
  }

  const selectedPlanData = plans.find(p => p.id === selectedPlan)

  return (
    <div className="max-w-6xl mx-auto p-6">
      {!showPayment ? (
        <>
          {/* Header */}
          <div className="text-center mb-12">
            <h1 className="text-4xl font-bold text-white mb-4">
              Launch Your AI App in 24 Hours
            </h1>
            <p className="text-xl text-gray-300 mb-6">
              Choose your sprint plan and start building your AI-powered app today
            </p>
            <div className="flex items-center justify-center gap-4 text-sm text-gray-400">
              <div className="flex items-center gap-2">
                <Shield className="w-4 h-4 text-green-400" />
                Secure Payment
              </div>
              <div className="flex items-center gap-2">
                <Zap className="w-4 h-4 text-yellow-400" />
                Instant Access
              </div>
              <div className="flex items-center gap-2">
                <Star className="w-4 h-4 text-purple-400" />
                30-Day Guarantee
              </div>
            </div>
          </div>

          {/* Plans Grid */}
          <div className="grid md:grid-cols-3 gap-8 mb-12">
            {plans.map((plan) => (
              <div
                key={plan.id}
                className={`
                  relative bg-slate-800/50 backdrop-blur rounded-2xl p-6 border-2 transition-all cursor-pointer
                  ${selectedPlan === plan.id 
                    ? 'border-purple-500 ring-2 ring-purple-500/20 transform scale-105' 
                    : 'border-slate-700 hover:border-slate-600'
                  }
                  ${plan.popular ? 'ring-2 ring-green-500/30' : ''}
                `}
                onClick={() => setSelectedPlan(plan.id)}
              >
                {plan.popular && (
                  <div className="absolute -top-3 left-1/2 transform -translate-x-1/2">
                    <span className="bg-green-500 text-white px-4 py-1 rounded-full text-sm font-semibold">
                      Most Popular
                    </span>
                  </div>
                )}

                <div className="text-center mb-6">
                  <h3 className="text-2xl font-bold text-white mb-2">{plan.name}</h3>
                  <div className="text-4xl font-bold text-white mb-2">
                    ${plan.price}
                    <span className="text-lg text-gray-400 font-normal">/sprint</span>
                  </div>
                  <p className="text-gray-400">{plan.description}</p>
                </div>

                <ul className="space-y-3 mb-6">
                  {plan.features.map((feature, index) => (
                    <li key={index} className="flex items-center gap-3 text-gray-300">
                      <Check className="w-5 h-5 text-green-400 flex-shrink-0" />
                      <span>{feature}</span>
                    </li>
                  ))}
                </ul>

                <div className="text-center">
                  <div className={`
                    w-4 h-4 rounded-full border-2 mx-auto
                    ${selectedPlan === plan.id 
                      ? 'bg-purple-500 border-purple-500' 
                      : 'border-gray-600'
                    }
                  `}>
                    {selectedPlan === plan.id && (
                      <div className="w-full h-full rounded-full bg-white scale-50"></div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Purchase Button */}
          <div className="text-center">
            <button
              onClick={handlePurchase}
              disabled={isProcessing}
              className="bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-bold py-4 px-12 rounded-xl text-lg transition-all transform hover:scale-105 disabled:opacity-50 disabled:scale-100 disabled:cursor-not-allowed flex items-center gap-3 mx-auto"
            >
              {isProcessing ? (
                <>
                  <div className="animate-spin rounded-full h-5 w-5 border-2 border-white border-t-transparent"></div>
                  Processing...
                </>
              ) : (
                <>
                  <CreditCard className="w-5 h-5" />
                  Start ${selectedPlanData?.price} Sprint Now
                </>
              )}
            </button>
            
            <p className="text-sm text-gray-400 mt-4">
              Secure checkout powered by Stripe • 30-day money-back guarantee
            </p>
          </div>
        </>
      ) : (
        <div className="max-w-md mx-auto bg-slate-800/50 backdrop-blur rounded-2xl p-8">
          <div className="text-center mb-6">
            <div className="w-16 h-16 bg-purple-600 rounded-full flex items-center justify-center mx-auto mb-4">
              <CreditCard className="w-8 h-8 text-white" />
            </div>
            <h2 className="text-2xl font-bold text-white mb-2">Complete Your Purchase</h2>
            <p className="text-gray-400">
              You're getting the <strong>{selectedPlanData?.name}</strong> plan for <strong>${selectedPlanData?.price}</strong>
            </p>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Card Number
              </label>
              <input
                type="text"
                placeholder="1234 5678 9012 3456"
                className="w-full px-4 py-3 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Expiry Date
                </label>
                <input
                  type="text"
                  placeholder="MM/YY"
                  className="w-full px-4 py-3 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  CVC
                </label>
                <input
                  type="text"
                  placeholder="123"
                  className="w-full px-4 py-3 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Cardholder Name
              </label>
              <input
                type="text"
                placeholder="John Doe"
                className="w-full px-4 py-3 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>

            <button
              onClick={() => {
                setIsProcessing(true)
                setTimeout(() => {
                  setIsProcessing(false)
                  onPurchaseComplete?.(selectedPlan)
                  alert('Purchase successful! Starting your sprint...')
                }, 2000)
              }}
              disabled={isProcessing}
              className="w-full bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-bold py-4 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isProcessing ? (
                <>
                  <div className="animate-spin rounded-full h-5 w-5 border-2 border-white border-t-transparent inline-block mr-2"></div>
                  Processing Payment...
                </>
              ) : (
                `Complete Purchase - $${selectedPlanData?.price}`
              )}
            </button>
          </div>

          <div className="text-center mt-6">
            <button
              onClick={() => setShowPayment(false)}
              className="text-gray-400 hover:text-white transition-colors"
            >
              ← Back to Plans
            </button>
          </div>
        </div>
      )}
    </div>
  )
}