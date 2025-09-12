'use client'

import { ArrowRight, Globe, Plane, Shield, Users, Zap } from 'lucide-react'
import Link from 'next/link'

export default function HomePage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Hero Section */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-16">
        <div className="text-center">
          <div className="flex justify-center items-center mb-6">
            <div className="bg-blue-600 rounded-full p-3 mr-4">
              <Plane className="h-8 w-8 text-white" />
            </div>
            <h1 className="text-4xl md:text-6xl font-bold text-gray-900">
              AiCan <span className="text-blue-600">Fly</span>
            </h1>
          </div>
          
          <h2 className="text-xl md:text-2xl text-gray-600 mb-8 max-w-3xl mx-auto">
            Launch AI-Powered Apps in 24 Hours
          </h2>
          
          <p className="text-lg text-gray-700 mb-12 max-w-2xl mx-auto">
            Build and deploy production-ready AI-powered multimodal applications using orchestrated agent workflows with enterprise-grade infrastructure.
          </p>

          <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
            <Link 
              href="/chat" 
              className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-4 rounded-lg font-semibold flex items-center transition-colors duration-200"
            >
              Start Building <ArrowRight className="ml-2 h-5 w-5" />
            </Link>
            
            <Link 
              href="/agents" 
              className="bg-purple-600 hover:bg-purple-700 text-white px-8 py-4 rounded-lg font-semibold flex items-center transition-colors duration-200"
            >
              <Users className="mr-2 h-5 w-5" />
              Memory Agents
            </Link>
            
            <Link 
              href="/api/health" 
              className="bg-green-100 hover:bg-green-200 text-green-700 px-8 py-4 rounded-lg font-semibold flex items-center transition-colors duration-200"
            >
              <Shield className="mr-2 h-5 w-5" />
              System Health
            </Link>
            
            <Link 
              href="/dashboard" 
              className="bg-indigo-600 hover:bg-indigo-700 text-white px-8 py-4 rounded-lg font-semibold flex items-center transition-colors duration-200"
            >
              <Shield className="mr-2 h-5 w-5" />
              Unified Dashboard
            </Link>
          </div>
        </div>
      </div>

      {/* Features Section */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="bg-white rounded-xl p-6 shadow-lg">
            <div className="bg-blue-100 rounded-full p-3 w-fit mb-4">
              <Zap className="h-6 w-6 text-blue-600" />
            </div>
            <h3 className="text-xl font-semibold text-gray-900 mb-3">
              Lightning Fast Development
            </h3>
            <p className="text-gray-600">
              Deploy production-ready AI apps in 24 hours with our enterprise orchestration platform
            </p>
          </div>

          <div className="bg-white rounded-xl p-6 shadow-lg">
            <div className="bg-green-100 rounded-full p-3 w-fit mb-4">
              <Shield className="h-6 w-6 text-green-600" />
            </div>
            <h3 className="text-xl font-semibold text-gray-900 mb-3">
              Enterprise Security
            </h3>
            <p className="text-gray-600">
              Built with enterprise-grade security, monitoring, and compliance standards
            </p>
          </div>

          <div className="bg-white rounded-xl p-6 shadow-lg">
            <div className="bg-purple-100 rounded-full p-3 w-fit mb-4">
              <Globe className="h-6 w-6 text-purple-600" />
            </div>
            <h3 className="text-xl font-semibold text-gray-900 mb-3">
              Global Scale
            </h3>
            <p className="text-gray-600">
              Orchestrated agent workflows with Microsoft patterns and cloud-native architecture
            </p>
          </div>
        </div>
      </div>

      {/* Status Section */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="bg-white rounded-xl p-8 shadow-lg">
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-2xl font-semibold text-gray-900">
              System Status
            </h3>
            <div className="flex items-center">
              <div className="w-3 h-3 bg-green-400 rounded-full mr-2"></div>
              <span className="text-green-700 font-medium">Operational</span>
            </div>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="text-center p-4 border rounded-lg">
              <div className="text-2xl font-bold text-blue-600">✓</div>
              <div className="text-sm text-gray-600 mt-2">PWA Ready</div>
            </div>
            
            <div className="text-center p-4 border rounded-lg">
              <div className="text-2xl font-bold text-green-600">✓</div>
              <div className="text-sm text-gray-600 mt-2">API Health</div>
            </div>
            
            <div className="text-center p-4 border rounded-lg">
              <div className="text-2xl font-bold text-yellow-600">⚠</div>
              <div className="text-sm text-gray-600 mt-2">25/88 Tests</div>
            </div>
            
            <div className="text-center p-4 border rounded-lg">
              <div className="text-2xl font-bold text-blue-600">⚡</div>
              <div className="text-sm text-gray-600 mt-2">Golden Path</div>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="bg-gray-900 text-white py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center">
            <div className="flex justify-center items-center mb-4">
              <Plane className="h-6 w-6 mr-2" />
              <span className="text-xl font-semibold">AiCan Fly</span>
            </div>
            <p className="text-gray-400">
              Enterprise Golden Path System - Built with industry best practices
            </p>
            <p className="text-sm text-gray-500 mt-2">
              Powered by Microsoft orchestration patterns + Google/AWS/Salesforce platform engineering
            </p>
          </div>
        </div>
      </footer>
    </div>
  )
}