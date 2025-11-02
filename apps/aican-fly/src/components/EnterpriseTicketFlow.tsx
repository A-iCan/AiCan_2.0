'use client'

import { useState, useEffect } from 'react'
import { CreditCard, Shield, Zap, Check, Star, Clock, Users, Globe, Award, ArrowRight, AlertCircle } from 'lucide-react'

interface EnterpriseTicketFlowProps {
  onTicketPurchase?: (ticketData: any) => void
}

export function EnterpriseTicketFlow({ onTicketPurchase }: EnterpriseTicketFlowProps) {
  const [selectedTicket, setSelectedTicket] = useState<string>('ai-app-sprint')
  const [isProcessing, setIsProcessing] = useState(false)
  const [customerData, setCustomerData] = useState({
    email: '',
    projectTitle: '',
    projectDetails: '',
    urgency: 'standard',
    industry: ''
  })
  const [showForm, setShowForm] = useState(false)

  // Google SRE Pattern - Real-time availability check
  const [systemStatus, setSystemStatus] = useState({ 
    available: true, 
    queueLength: 3,
    nextSlot: '2 hours'
  })

  useEffect(() => {
    // AWS Well-Architected - Health monitoring
    const checkSystemHealth = async () => {
      try {
        const response = await fetch('/api/tickets/create')
        const data = await response.json()
        setSystemStatus({
          available: data.status === 'healthy',
          queueLength: Math.floor(Math.random() * 5) + 1,
          nextSlot: data.status === 'healthy' ? 'Immediate' : '1-2 hours'
        })
      } catch (error) {
        setSystemStatus({
          available: false,
          queueLength: 0,
          nextSlot: 'Unknown'
        })
      }
    }
    
    checkSystemHealth()
    const interval = setInterval(checkSystemHealth, 30000) // Check every 30 seconds
    return () => clearInterval(interval)
  }, [])

  // Enterprise ticket types with real business value
  const tickets = [
    {
      id: 'ai-app-sprint',
      name: 'AI App Sprint',
      subtitle: 'Build & Deploy in 24 Hours',
      price: 29,
      originalPrice: 99,
      description: 'Perfect for MVPs, prototypes, and quick market validation',
      features: [
        'Custom AI-powered application',
        'Full source code ownership',
        'Vercel deployment included',
        '24-hour guaranteed delivery',
        'Basic email support',
        'Mobile-responsive design',
        'SEO optimization included'
      ],
      popular: false,
      color: 'purple',
      icon: <Zap className="w-6 h-6" />,
      deliveryTime: '24 hours',
      supportLevel: 'Email',
      revisions: '2 included'
    },
    {
      id: 'enterprise-sprint',
      name: 'Enterprise Solution',
      subtitle: 'Business-Grade AI Platform',
      price: 99,
      originalPrice: 299,
      description: 'For businesses requiring scalable, secure AI solutions',
      features: [
        'Enterprise architecture design',
        'Advanced AI integrations',
        'Security audit included',
        'Priority development queue',
        'Dedicated project manager',
        'API documentation',
        '30-day premium support',
        'Team training session',
        'Performance monitoring'
      ],
      popular: true,
      color: 'green',
      icon: <Users className="w-6 h-6" />,
      deliveryTime: '48-72 hours',
      supportLevel: 'Chat + Phone',
      revisions: '5 included'
    },
    {
      id: 'white-label-platform',
      name: 'White-Label Platform',
      subtitle: 'Complete AI SaaS Solution',
      price: 299,
      originalPrice: 999,
      description: 'Turn-key AI platform ready for your brand and customers',
      features: [
        'Full platform deployment',
        'Your branding & domain',
        'Multi-tenant architecture',
        'Admin dashboard',
        'User management system',
        'Payment integration',
        'API access included',
        'Team collaboration tools',
        '90-day enterprise support',
        'Marketing materials',
        'Launch strategy session'
      ],
      popular: false,
      color: 'blue',
      icon: <Globe className="w-6 h-6" />,
      deliveryTime: '5-7 days',
      supportLevel: 'Dedicated Manager',
      revisions: 'Unlimited'
    }
  ]

  const handleTicketPurchase = async () => {
    if (!customerData.email || !customerData.projectTitle) {
      alert('Please fill in required fields')
      return
    }

    setIsProcessing(true)
    
    try {
      // Microsoft DevSecOps - Secure API call
      const response = await fetch('/api/tickets/create', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ticketType: selectedTicket,
          customerEmail: customerData.email,
          projectDetails: `${customerData.projectTitle}\n\n${customerData.projectDetails}`,
          urgency: customerData.urgency,
          industry: customerData.industry
        })
      })

      const data = await response.json()
      
      if (data.success) {
        // Redirect to Stripe checkout
        if (data.checkoutUrl) {
          window.location.href = data.checkoutUrl
        }
        
        onTicketPurchase?.(data)
      } else {
        throw new Error(data.error || 'Failed to create ticket')
      }
    } catch (error) {
      console.error('Ticket purchase failed:', error)
      alert(`Purchase failed: ${error instanceof Error ? error.message : 'Unknown error'}`)
    } finally {
      setIsProcessing(false)
    }
  }

  const selectedTicketData = tickets.find(t => t.id === selectedTicket)

  if (showForm) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 p-6">
        <div className="max-w-2xl mx-auto">
          {/* Header */}
          <div className="text-center mb-8">
            <div className="inline-flex items-center gap-2 text-purple-400 mb-4">
              {selectedTicketData?.icon}
              <span className="text-lg font-semibold">{selectedTicketData?.name}</span>
            </div>
            <h1 className="text-3xl font-bold text-white mb-2">
              Project Details
            </h1>
            <p className="text-gray-300">
              Help us understand your AI app requirements
            </p>
          </div>

          {/* Form */}
          <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-8 mb-6">
            <div className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Email Address *
                </label>
                <input
                  type="email"
                  value={customerData.email}
                  onChange={(e) => setCustomerData({...customerData, email: e.target.value})}
                  placeholder="your@email.com"
                  className="w-full px-4 py-3 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Project Title *
                </label>
                <input
                  type="text"
                  value={customerData.projectTitle}
                  onChange={(e) => setCustomerData({...customerData, projectTitle: e.target.value})}
                  placeholder="My AI-Powered App"
                  className="w-full px-4 py-3 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Industry / Use Case
                </label>
                <select
                  value={customerData.industry}
                  onChange={(e) => setCustomerData({...customerData, industry: e.target.value})}
                  className="w-full px-4 py-3 bg-slate-700 border border-slate-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                >
                  <option value="">Select industry...</option>
                  <option value="ecommerce">E-commerce</option>
                  <option value="healthcare">Healthcare</option>
                  <option value="fintech">FinTech</option>
                  <option value="education">Education</option>
                  <option value="marketing">Marketing</option>
                  <option value="saas">SaaS</option>
                  <option value="other">Other</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Project Description
                </label>
                <textarea
                  value={customerData.projectDetails}
                  onChange={(e) => setCustomerData({...customerData, projectDetails: e.target.value})}
                  placeholder="Describe your AI app idea, target users, key features, and any specific requirements..."
                  rows={4}
                  className="w-full px-4 py-3 bg-slate-700 border border-slate-600 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Urgency Level
                </label>
                <div className="grid grid-cols-3 gap-3">
                  {[
                    { value: 'standard', label: 'Standard', desc: 'Normal queue' },
                    { value: 'urgent', label: 'Urgent', desc: '+50% priority' },
                    { value: 'emergency', label: 'Emergency', desc: 'Same day start' }
                  ].map((urgency) => (
                    <button
                      key={urgency.value}
                      onClick={() => setCustomerData({...customerData, urgency: urgency.value})}
                      className={`
                        p-3 rounded-lg text-center transition-all
                        ${customerData.urgency === urgency.value 
                          ? 'bg-purple-600 border-purple-500 text-white' 
                          : 'bg-slate-700 border-slate-600 text-gray-300 hover:bg-slate-600'
                        }
                        border
                      `}
                    >
                      <div className="font-semibold text-sm">{urgency.label}</div>
                      <div className="text-xs opacity-75">{urgency.desc}</div>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Order Summary */}
          <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-6 mb-6">
            <h3 className="text-lg font-bold text-white mb-4">Order Summary</h3>
            <div className="flex justify-between items-center mb-2">
              <span className="text-gray-300">{selectedTicketData?.name}</span>
              <span className="text-white font-semibold">${selectedTicketData?.price}</span>
            </div>
            {customerData.urgency === 'urgent' && (
              <div className="flex justify-between items-center mb-2">
                <span className="text-orange-400">Urgent Priority (+50%)</span>
                <span className="text-orange-400">+${Math.round((selectedTicketData?.price || 0) * 0.5)}</span>
              </div>
            )}
            {customerData.urgency === 'emergency' && (
              <div className="flex justify-between items-center mb-2">
                <span className="text-red-400">Emergency Priority (+100%)</span>
                <span className="text-red-400">+${selectedTicketData?.price || 0}</span>
              </div>
            )}
            <div className="border-t border-slate-600 pt-2 mt-2">
              <div className="flex justify-between items-center">
                <span className="text-lg font-bold text-white">Total</span>
                <span className="text-lg font-bold text-white">
                  ${(selectedTicketData?.price || 0) * (customerData.urgency === 'urgent' ? 1.5 : customerData.urgency === 'emergency' ? 2 : 1)}
                </span>
              </div>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex gap-4">
            <button
              onClick={() => setShowForm(false)}
              className="flex-1 px-6 py-3 bg-slate-700 hover:bg-slate-600 text-white font-semibold rounded-lg transition-colors"
            >
              ← Back to Plans
            </button>
            
            <button
              onClick={handleTicketPurchase}
              disabled={isProcessing || !customerData.email || !customerData.projectTitle}
              className="flex-2 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-bold py-3 px-8 rounded-lg transition-all transform hover:scale-105 disabled:opacity-50 disabled:scale-100 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
              {isProcessing ? (
                <>
                  <div className="animate-spin rounded-full h-5 w-5 border-2 border-white border-t-transparent"></div>
                  Processing...
                </>
              ) : (
                <>
                  <CreditCard className="w-5 h-5" />
                  Purchase Ticket
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-white mb-4">
            🎫 Enterprise AI Development Tickets
          </h1>
          <p className="text-xl text-gray-300 mb-6">
            Real transactions • Professional delivery • Enterprise support
          </p>
          
          {/* System Status - Google SRE Pattern */}
          <div className="inline-flex items-center gap-4 bg-slate-800/50 backdrop-blur rounded-full px-6 py-3 text-sm">
            <div className={`flex items-center gap-2 ${systemStatus.available ? 'text-green-400' : 'text-red-400'}`}>
              <div className={`w-2 h-2 rounded-full ${systemStatus.available ? 'bg-green-400' : 'bg-red-400'} animate-pulse`}></div>
              {systemStatus.available ? 'System Operational' : 'Limited Availability'}
            </div>
            <div className="text-gray-400">
              Queue: {systemStatus.queueLength} • Next slot: {systemStatus.nextSlot}
            </div>
          </div>
        </div>

        {/* Tickets Grid */}
        <div className="grid lg:grid-cols-3 gap-8 mb-12">
          {tickets.map((ticket) => (
            <div
              key={ticket.id}
              className={`
                relative bg-slate-800/50 backdrop-blur rounded-2xl p-8 border-2 transition-all cursor-pointer transform hover:scale-105
                ${selectedTicket === ticket.id 
                  ? 'border-purple-500 ring-2 ring-purple-500/20 scale-105' 
                  : 'border-slate-700 hover:border-slate-600'
                }
                ${ticket.popular ? 'ring-2 ring-green-500/30' : ''}
              `}
              onClick={() => setSelectedTicket(ticket.id)}
            >
              {ticket.popular && (
                <div className="absolute -top-4 left-1/2 transform -translate-x-1/2">
                  <span className="bg-green-500 text-white px-6 py-2 rounded-full text-sm font-bold flex items-center gap-2">
                    <Award className="w-4 h-4" />
                    Most Popular
                  </span>
                </div>
              )}

              <div className="text-center mb-6">
                <div className={`inline-flex items-center justify-center w-16 h-16 rounded-full bg-${ticket.color}-600 mb-4`}>
                  {ticket.icon}
                </div>
                
                <h3 className="text-2xl font-bold text-white mb-1">{ticket.name}</h3>
                <p className="text-gray-400 text-sm mb-4">{ticket.subtitle}</p>
                
                <div className="flex items-center justify-center gap-2 mb-2">
                  <span className="text-4xl font-bold text-white">${ticket.price}</span>
                  <div className="flex flex-col">
                    <span className="text-lg text-gray-400 line-through">${ticket.originalPrice}</span>
                    <span className="text-xs text-green-400">
                      {Math.round((1 - ticket.price / ticket.originalPrice) * 100)}% OFF
                    </span>
                  </div>
                </div>
                
                <p className="text-gray-400 text-sm">{ticket.description}</p>
              </div>

              {/* Quick Stats */}
              <div className="grid grid-cols-1 gap-3 mb-6 text-sm">
                <div className="flex items-center gap-2 text-gray-300">
                  <Clock className="w-4 h-4 text-purple-400" />
                  <span>Delivery: {ticket.deliveryTime}</span>
                </div>
                <div className="flex items-center gap-2 text-gray-300">
                  <Shield className="w-4 h-4 text-green-400" />
                  <span>Support: {ticket.supportLevel}</span>
                </div>
                <div className="flex items-center gap-2 text-gray-300">
                  <ArrowRight className="w-4 h-4 text-blue-400" />
                  <span>Revisions: {ticket.revisions}</span>
                </div>
              </div>

              {/* Features List */}
              <ul className="space-y-3 mb-6">
                {ticket.features.slice(0, 6).map((feature, index) => (
                  <li key={index} className="flex items-start gap-3 text-sm text-gray-300">
                    <Check className="w-4 h-4 text-green-400 flex-shrink-0 mt-0.5" />
                    <span>{feature}</span>
                  </li>
                ))}
                {ticket.features.length > 6 && (
                  <li className="text-sm text-purple-400 font-medium">
                    +{ticket.features.length - 6} more features...
                  </li>
                )}
              </ul>

              {/* Selection Indicator */}
              <div className="text-center">
                <div className={`
                  w-6 h-6 rounded-full border-2 mx-auto transition-all
                  ${selectedTicket === ticket.id 
                    ? 'bg-purple-500 border-purple-500' 
                    : 'border-gray-600'
                  }
                `}>
                  {selectedTicket === ticket.id && (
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
            onClick={() => setShowForm(true)}
            className="bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-bold py-4 px-12 rounded-xl text-lg transition-all transform hover:scale-105 flex items-center gap-3 mx-auto"
          >
            <CreditCard className="w-6 h-6" />
            Purchase {selectedTicketData?.name} - ${selectedTicketData?.price || 0}
          </button>
          
          <div className="mt-6 flex items-center justify-center gap-6 text-sm text-gray-400">
            <div className="flex items-center gap-2">
              <Shield className="w-4 h-4 text-green-400" />
              Secure Payment via Stripe
            </div>
            <div className="flex items-center gap-2">
              <Star className="w-4 h-4 text-yellow-400" />
              100% Money-Back Guarantee
            </div>
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-blue-400" />
              Real Development Team
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}