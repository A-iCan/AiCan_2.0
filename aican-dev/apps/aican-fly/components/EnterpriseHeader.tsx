/**
 * Enterprise Header Component
 * Following Salesforce Lightning Design & Google Material patterns
 */

'use client'

export function EnterpriseHeader() {
  return (
    <header className="bg-white shadow-sm border-b border-gray-200">
      <div className="container mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              <div className="w-8 h-8 bg-blue-600 rounded-md flex items-center justify-center">
                <span className="text-white font-bold text-lg">✈</span>
              </div>
              <h1 className="heading-2 text-gray-900">AiCan Fly</h1>
            </div>
            <span className="body-small bg-blue-100 text-blue-700 px-2 py-1 rounded">
              Enterprise
            </span>
          </div>
          
          <div className="flex items-center space-x-4">
            <div className="body-small text-gray-600">
              Powered by S² System
            </div>
            <div className="status-success px-2 py-1 rounded text-xs">
              ✅ Online
            </div>
          </div>
        </div>
      </div>
    </header>
  )
}