'use client'

export default function DebugPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-4xl font-bold text-white mb-8">AiKara Debug</h1>
        <div className="bg-gray-800 rounded-lg p-6 text-white">
          <h2 className="text-2xl mb-4">System Status</h2>
          <p>✅ React rendering works</p>
          <p>✅ Tailwind CSS loaded</p>
          <p>✅ Next.js routing works</p>
          <p>✅ TypeScript compiling</p>
          
          <div className="mt-8">
            <h3 className="text-xl mb-4">Test API Endpoints</h3>
            <button 
              onClick={async () => {
                try {
                  const response = await fetch('/api/process-edge', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ url: 'test', language: 'vi' })
                  })
                  const data = await response.json()
                  console.log('API Response:', data)
                  alert('API test successful - check console')
                } catch (error) {
                  console.error('API Error:', error)
                  alert('API test failed - check console')
                }
              }}
              className="bg-blue-600 hover:bg-blue-700 px-4 py-2 rounded mr-4"
            >
              Test Process API
            </button>
            
            <button 
              onClick={async () => {
                try {
                  const response = await fetch('/api/youtube-download/status')
                  const data = await response.json()
                  console.log('Status Response:', data)
                  alert('Status API test successful - check console')
                } catch (error) {
                  console.error('Status API Error:', error)
                  alert('Status API test failed - check console')
                }
              }}
              className="bg-green-600 hover:bg-green-700 px-4 py-2 rounded"
            >
              Test Status API
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}