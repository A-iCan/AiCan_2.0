'use client'

import { useEffect, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import { CheckCircle, Rocket, Clock, ArrowRight, Users, Shield, Calendar } from 'lucide-react'

export default function TicketSuccessPage() {
  const searchParams = useSearchParams()
  const sessionId = searchParams.get('session_id')
  const ticketId = searchParams.get('ticket_id')
  const [timeRemaining, setTimeRemaining] = useState(24 * 60 * 60) // 24 hours in seconds
  const [ticketData, setTicketData] = useState<any>(null)

  useEffect(() => {
    // Countdown timer for delivery
    const interval = setInterval(() => {
      setTimeRemaining(prev => Math.max(0, prev - 1))
    }, 1000)

    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    // Fetch ticket details from session
    const fetchTicketData = async () => {
      if (sessionId) {
        try {
          const response = await fetch(`/api/tickets/status?session_id=${sessionId}`)
          const data = await response.json()
          setTicketData(data)
        } catch (error) {
          console.error('Failed to fetch ticket data:', error)
        }
      }
    }
    
    fetchTicketData()
  }, [sessionId])

  const formatTime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    const secs = seconds % 60
    return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
  }

  const deliveryEstimates = {
    'ai-app-sprint': { time: '24 hours', icon: '⚡' },
    'enterprise-sprint': { time: '48-72 hours', icon: '🚀' },
    'white-label-platform': { time: '5-7 days', icon: '🏢' }
  }

  const currentTicketType = ticketData?.ticketType || 'ai-app-sprint'
  const estimate = deliveryEstimates[currentTicketType as keyof typeof deliveryEstimates] || deliveryEstimates['ai-app-sprint']

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 flex items-center justify-center p-6">
      <div className="max-w-4xl w-full">
        {/* Success Animation */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-32 h-32 bg-green-500 rounded-full mb-6 animate-bounce">
            <CheckCircle className="w-16 h-16 text-white" />
          </div>
          
          <h1 className="text-5xl font-bold text-white mb-4">
            🎫 Ticket Purchased Successfully!
          </h1>
          
          <p className="text-xl text-gray-300 mb-6">
            Your AI development project is now in our enterprise queue
          </p>
          
          <div className="inline-flex items-center gap-3 bg-green-900/30 backdrop-blur rounded-full px-6 py-3 text-green-300">
            <Shield className="w-5 h-5" />
            <span className="font-semibold">Real Development Team Assigned</span>
          </div>
        </div>

        {/* Ticket Details Grid */}
        <div className="grid lg:grid-cols-2 gap-8 mb-8">
          {/* Left Column - Delivery Timeline */}
          <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-8">
            <h2 className="text-2xl font-bold text-white mb-6 flex items-center gap-2">
              <Clock className="w-8 h-8 text-purple-400" />
              Delivery Timeline
            </h2>
            
            <div className="text-center mb-6">
              <div className="text-6xl font-mono font-bold text-white mb-2">
                {estimate.time}
              </div>
              <p className="text-gray-400">
                Estimated delivery time
              </p>
            </div>

            <div className="bg-gradient-to-r from-purple-600 to-blue-600 rounded-full h-6 w-full mb-4">
              <div className="bg-green-500 h-full rounded-full animate-pulse" style={{ width: '10%' }}></div>
            </div>
            
            <p className="text-sm text-gray-400 text-center">
              Project Status: Requirements Analysis Started
            </p>
          </div>

          {/* Right Column - What Happens Next */}
          <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-8">
            <h3 className="text-2xl font-bold text-white mb-6 flex items-center gap-2">
              <Rocket className="w-8 h-8 text-purple-400" />
              Enterprise Development Process
            </h3>

            <div className="space-y-6">
              <div className="flex items-start gap-4">
                <div className="w-10 h-10 bg-purple-600 rounded-full flex items-center justify-center flex-shrink-0">
                  <span className="text-white font-bold">1</span>
                </div>
                <div>
                  <h4 className="text-white font-semibold mb-1">Requirements Analysis</h4>
                  <p className="text-gray-400 text-sm">Our senior developers review your project details and create technical specifications</p>
                  <div className="text-xs text-green-400 mt-1">✅ IN PROGRESS</div>
                </div>
              </div>

              <div className="flex items-start gap-4">
                <div className="w-10 h-10 bg-blue-600 rounded-full flex items-center justify-center flex-shrink-0">
                  <span className="text-white font-bold">2</span>
                </div>
                <div>
                  <h4 className="text-white font-semibold mb-1">Architecture Design</h4>
                  <p className="text-gray-400 text-sm">System architecture and AI model selection based on your requirements</p>
                  <div className="text-xs text-yellow-400 mt-1">⏳ QUEUED</div>
                </div>
              </div>

              <div className="flex items-start gap-4">
                <div className="w-10 h-10 bg-green-600 rounded-full flex items-center justify-center flex-shrink-0">
                  <span className="text-white font-bold">3</span>
                </div>
                <div>
                  <h4 className="text-white font-semibold mb-1">Development Sprint</h4>
                  <p className="text-gray-400 text-sm">Rapid development using our AI-powered development tools and frameworks</p>
                  <div className="text-xs text-gray-400 mt-1">⏳ PENDING</div>
                </div>
              </div>

              <div className="flex items-start gap-4">
                <div className="w-10 h-10 bg-indigo-600 rounded-full flex items-center justify-center flex-shrink-0">
                  <span className="text-white font-bold">4</span>
                </div>
                <div>
                  <h4 className="text-white font-semibold mb-1">Quality Assurance & Delivery</h4>
                  <p className="text-gray-400 text-sm">Testing, optimization, and deployment to your production environment</p>
                  <div className="text-xs text-gray-400 mt-1">⏳ SCHEDULED</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Ticket Information */}
        <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-8 mb-8">
          <h3 className="text-xl font-bold text-white mb-6">Ticket Information</h3>
          
          <div className="grid md:grid-cols-3 gap-6 text-center">
            <div>
              <div className="text-2xl font-bold text-white mb-1">
                {ticketId?.split('_')[1]?.substring(0, 8).toUpperCase() || 'LOADING...'}
              </div>
              <div className="text-sm text-gray-400">Ticket ID</div>
            </div>
            
            <div>
              <div className="text-2xl font-bold text-white mb-1">
                {estimate.icon} {currentTicketType.replace('-', ' ').toUpperCase()}
              </div>
              <div className="text-sm text-gray-400">Service Type</div>
            </div>
            
            <div>
              <div className="text-2xl font-bold text-white mb-1">
                {new Date().toLocaleDateString()}
              </div>
              <div className="text-sm text-gray-400">Purchase Date</div>
            </div>
          </div>
        </div>

        {/* Customer Support */}
        <div className="bg-slate-800/50 backdrop-blur rounded-2xl p-8 mb-8">
          <h3 className="text-xl font-bold text-white mb-6 flex items-center gap-2">
            <Users className="w-6 h-6 text-purple-400" />
            Your Dedicated Support Team
          </h3>
          
          <div className="grid md:grid-cols-3 gap-6">
            <div className="text-center">
              <div className="w-16 h-16 bg-gradient-to-r from-purple-600 to-blue-600 rounded-full mx-auto mb-3 flex items-center justify-center">
                <span className="text-white font-bold text-lg">PM</span>
              </div>
              <div className="text-white font-semibold mb-1">Project Manager</div>
              <div className="text-gray-400 text-sm">Overall coordination & updates</div>
            </div>
            
            <div className="text-center">
              <div className="w-16 h-16 bg-gradient-to-r from-green-600 to-emerald-600 rounded-full mx-auto mb-3 flex items-center justify-center">
                <span className="text-white font-bold text-lg">SD</span>
              </div>
              <div className="text-white font-semibold mb-1">Senior Developer</div>
              <div className="text-gray-400 text-sm">Technical implementation</div>
            </div>
            
            <div className="text-center">
              <div className="w-16 h-16 bg-gradient-to-r from-orange-600 to-red-600 rounded-full mx-auto mb-3 flex items-center justify-center">
                <span className="text-white font-bold text-lg">QA</span>
              </div>
              <div className="text-white font-semibold mb-1">QA Engineer</div>
              <div className="text-gray-400 text-sm">Testing & quality assurance</div>
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex gap-4">
          <button
            onClick={() => window.location.href = '/?ticket=active'}
            className="flex-1 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white font-bold py-4 px-6 rounded-xl transition-all transform hover:scale-105 flex items-center justify-center gap-2"
          >
            <span>View Project Dashboard</span>
            <ArrowRight className="w-5 h-5" />
          </button>

          <button
            onClick={() => window.location.href = '/support'}
            className="px-8 py-4 bg-slate-700 hover:bg-slate-600 text-white font-semibold rounded-xl transition-colors flex items-center gap-2"
          >
            <Users className="w-5 h-5" />
            Contact Team
          </button>
          
          <button
            onClick={() => window.open(`mailto:support@aicanfly.com?subject=Ticket ${ticketId}`, '_blank')}
            className="px-8 py-4 bg-slate-700 hover:bg-slate-600 text-white font-semibold rounded-xl transition-colors flex items-center gap-2"
          >
            <Calendar className="w-5 h-5" />
            Schedule Call
          </button>
        </div>

        {/* Footer */}
        <div className="text-center mt-8">
          <p className="text-gray-400 text-sm mb-2">
            You'll receive email updates at each project milestone
          </p>
          <p className="text-gray-500 text-xs">
            Questions? Contact your project manager at{' '}
            <a href={`mailto:pm@aicanfly.com?subject=Ticket ${ticketId}`} className="text-purple-400 hover:text-purple-300">
              pm@aicanfly.com
            </a>{' '}
            or call our enterprise line: +1 (555) FLY-APPS
          </p>
        </div>
      </div>
    </div>
  )
}