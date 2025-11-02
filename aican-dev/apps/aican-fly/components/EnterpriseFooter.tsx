/**
 * Enterprise Footer Component
 * Following Microsoft Fluent Design & AWS branding patterns
 */

'use client'

export function EnterpriseFooter() {
  return (
    <footer className="bg-gray-900 text-white py-12">
      <div className="container mx-auto px-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div>
            <h3 className="heading-3 mb-4">AiCan Fly</h3>
            <p className="body-small text-gray-300 mb-4">
              Enterprise-grade AI-powered flight search platform built with Google, AWS, and Microsoft best practices.
            </p>
            <div className="flex space-x-2">
              <span className="body-small bg-blue-600 px-2 py-1 rounded">S² Powered</span>
              <span className="body-small bg-green-600 px-2 py-1 rounded">Enterprise</span>
            </div>
          </div>
          
          <div>
            <h4 className="body-base font-medium mb-4">Enterprise Features</h4>
            <ul className="space-y-2 body-small text-gray-300">
              <li>🚀 Google-Speed Search</li>
              <li>🔒 AWS Security Standards</li>
              <li>🤖 Microsoft AI Integration</li>
              <li>⚡ Salesforce-Grade Automation</li>
            </ul>
          </div>
          
          <div>
            <h4 className="body-base font-medium mb-4">System Status</h4>
            <div className="space-y-2">
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-400 rounded-full"></div>
                <span className="body-small text-gray-300">API Status: Online</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-400 rounded-full"></div>
                <span className="body-small text-gray-300">S² System: Active</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-blue-400 rounded-full"></div>
                <span className="body-small text-gray-300">Environment: {process.env.NEXT_PUBLIC_ENV || 'Development'}</span>
              </div>
            </div>
          </div>
        </div>
        
        <div className="border-t border-gray-700 mt-8 pt-8 text-center">
          <p className="body-small text-gray-400">
            © 2025 AiCan Fly. Built with enterprise architecture following industry best practices.
          </p>
        </div>
      </div>
    </footer>
  )
}