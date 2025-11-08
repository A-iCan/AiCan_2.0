'use client'

import { useState } from 'react'

export default function SimplePage() {
  const [url, setUrl] = useState('')
  const [isProcessing, setIsProcessing] = useState(false)
  const [result, setResult] = useState<any>(null)

  const handleProcess = async () => {
    if (!url) {
      alert('Please provide a YouTube URL')
      return
    }

    setIsProcessing(true)
    setResult(null)

    try {
      const response = await fetch('/api/process-edge', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          url: url,
          quality: 'excellent',
          language: 'vi'
        }),
      })

      const data = await response.json()

      if (data.success) {
        setResult(data)
        alert('Processing complete!')
      } else {
        alert(data.error || 'Processing failed')
      }
    } catch (error) {
      console.error('Processing error:', error)
      alert('An error occurred during processing')
    } finally {
      setIsProcessing(false)
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-5xl font-bold text-center mb-8">
          <span className="bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
            AiKara Simple
          </span>
        </h1>
        
        <div className="bg-gray-800 rounded-2xl p-8 mb-8">
          <h2 className="text-2xl font-semibold mb-6 text-white">
            Create Your Karaoke
          </h2>

          <div className="space-y-6">
            <input
              type="text"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="Enter YouTube URL (e.g., https://youtube.com/watch?v=...)"
              className="w-full p-4 bg-gray-700 text-white rounded-lg border border-gray-600 focus:border-purple-500 focus:outline-none"
              disabled={isProcessing}
            />

            <button
              onClick={handleProcess}
              disabled={isProcessing || !url}
              className="w-full py-4 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 disabled:from-gray-600 disabled:to-gray-700 text-white font-semibold rounded-lg transition-all duration-300"
            >
              {isProcessing ? (
                <>
                  <div className="inline-block animate-spin rounded-full h-5 w-5 border-b-2 border-white mr-3" />
                  Processing...
                </>
              ) : (
                'Create Karaoke'
              )}
            </button>
          </div>
        </div>

        {/* Results */}
        {result && !isProcessing && (
          <div className="bg-gray-800 rounded-2xl p-8">
            <h3 className="text-2xl font-semibold mb-6 text-white">Karaoke Ready!</h3>
            
            {result.audioUrl && (
              <div className="mb-6">
                <p className="text-gray-300 mb-2">Audio:</p>
                <audio controls className="w-full">
                  <source src={result.audioUrl} type="audio/mpeg" />
                  Your browser does not support the audio element.
                </audio>
              </div>
            )}

            {result.lyrics && (
              <div className="mb-6">
                <p className="text-gray-300 mb-2">Lyrics:</p>
                <div className="bg-gray-700 rounded-lg p-4 max-h-40 overflow-y-auto">
                  {result.lyrics.map((line: any, index: number) => (
                    <p key={index} className="text-white mb-2">
                      {line.text}
                    </p>
                  ))}
                </div>
              </div>
            )}

            {result.qualityMetrics && (
              <div>
                <p className="text-gray-300 mb-2">Quality Metrics:</p>
                <div className="bg-gray-700 rounded-lg p-4 text-sm">
                  <div className="grid grid-cols-2 gap-4 text-gray-300">
                    <div>SDR: {result.qualityMetrics.sdr_db} dB</div>
                    <div>SNR: {result.qualityMetrics.snr_db} dB</div>
                    <div>Confidence: {(result.qualityMetrics.confidence_score * 100).toFixed(1)}%</div>
                    <div>Status: {result.qualityStatus?.status || 'excellent'}</div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </main>
  )
}