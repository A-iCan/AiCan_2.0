'use client'

import { useState } from 'react'
import toast from 'react-hot-toast'
import { 
  MusicalNoteIcon, 
  MicrophoneIcon, 
  VideoCameraIcon,
  SparklesIcon,
  PlayIcon,
  CloudArrowUpIcon,
  LanguageIcon,
} from '@heroicons/react/24/outline'
import URLInput from '@/components/URLInput'
import ProcessingStatus from '@/components/ProcessingStatus'
import KaraokePlayer from '@/components/KaraokePlayer'
import FeatureCard from '@/components/FeatureCard'
import { getVietnameseLyrics } from '@/lib/vietnamese-lyrics-api'

export default function Home() {
  const [url, setUrl] = useState('')
  const [isProcessing, setIsProcessing] = useState(false)
  const [processedData, setProcessedData] = useState<any>(null)
  const [uploadFile, setUploadFile] = useState<File | null>(null)

  const handleProcess = async () => {
    if (!url && !uploadFile) {
      toast.error('Please provide a YouTube URL or upload a file')
      return
    }

    setIsProcessing(true)
    setProcessedData(null)

    try {
      // First, process the audio/video
      const response = await fetch('/api/process-edge', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          url: url || undefined,
          quality: 'excellent',
          language: 'vi'
        }),
      })

      const data = await response.json()

      if (data.success) {
        // Fetch Vietnamese lyrics if URL is provided
        let vietnameseLyrics = null
        if (url) {
          try {
            const videoIdMatch = url.match(/(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})/)
            if (videoIdMatch) {
              const lyricsResult = await getVietnameseLyrics(videoIdMatch[1], {
                title: data.metadata?.title,
                dialect: 'north',
                includeTones: true
              })
              if (lyricsResult.success) {
                vietnameseLyrics = lyricsResult.lyrics
                toast.success('Vietnamese lyrics loaded successfully!')
              }
            }
          } catch (error) {
            console.warn('Vietnamese lyrics loading failed:', error)
            // Don't fail the entire process if lyrics fail
          }
        }

        setProcessedData({
          ...data,
          vietnameseLyrics
        })
        toast.success('Processing complete! Enjoy your karaoke experience')
      } else {
        toast.error(data.error || 'Processing failed')
      }
    } catch (error) {
      console.error('Processing error:', error)
      toast.error('An error occurred during processing')
    } finally {
      setIsProcessing(false)
    }
  }

  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      setUploadFile(file)
      setUrl('') // Clear URL when file is selected
      toast.success(`File selected: ${file.name}`)
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900">
      {/* Hero Section */}
      <div className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-purple-600/20 to-transparent" />
        
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-16">
          <div className="text-center">
            <h1 className="text-5xl md:text-7xl font-bold mb-6">
              <span className="bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">AiKara</span>
            </h1>
            
            <p className="text-xl md:text-2xl text-gray-300 mb-8 max-w-3xl mx-auto">
              Keep your music video exactly as it is - only remove the main vocal track. 
              Original video, timing, and quality preserved 100%.
            </p>

            <div className="flex flex-wrap justify-center gap-4 mb-12">
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <VideoCameraIcon className="w-5 h-5 text-pink-400" />
                <span>Original Video Preserved</span>
              </div>
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <MicrophoneIcon className="w-5 h-5 text-blue-400" />
                <span>Vocals Only Removed</span>
              </div>
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <LanguageIcon className="w-5 h-5 text-green-400" />
                <span>Vietnamese Lyrics Support</span>
              </div>
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <SparklesIcon className="w-5 h-5 text-purple-400" />
                <span>No Quality Loss</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20">
        {/* Input Section */}
        <div className="bg-gray-800/50 backdrop-blur-sm border border-gray-700/50 rounded-2xl p-8 mb-12">
          <h2 className="text-2xl font-semibold mb-6 flex items-center gap-3">
            <MusicalNoteIcon className="w-7 h-7 text-purple-400" />
            Create Your Karaoke
          </h2>

          <div className="space-y-6">
            <URLInput
              value={url}
              onChange={setUrl}
              onSubmit={handleProcess}
              disabled={isProcessing}
              placeholder="Enter YouTube URL (e.g., https://youtube.com/watch?v=...)"
            />

            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-gray-700" />
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-3 bg-gray-900 text-gray-400">OR</span>
              </div>
            </div>

            <div className="flex items-center justify-center">
              <label htmlFor="file-upload" className="cursor-pointer">
                <div className="flex items-center gap-3 px-6 py-3 bg-gray-800 hover:bg-gray-700 rounded-lg transition-colors">
                  <CloudArrowUpIcon className="w-6 h-6 text-gray-400" />
                  <span className="text-gray-300">
                    {uploadFile ? uploadFile.name : 'Upload audio/video file'}
                  </span>
                </div>
                <input
                  id="file-upload"
                  type="file"
                  onChange={handleFileUpload}
                  accept="audio/*,video/*"
                  className="hidden"
                  disabled={isProcessing}
                />
              </label>
            </div>

            <button
              onClick={handleProcess}
              disabled={isProcessing || (!url && !uploadFile)}
              className="w-full py-4 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 disabled:from-gray-600 disabled:to-gray-700 text-white font-semibold rounded-lg transition-all duration-300 flex items-center justify-center gap-3"
            >
              {isProcessing ? (
                <>
                  <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white" />
                  Processing...
                </>
              ) : (
                <>
                  <PlayIcon className="w-5 h-5" />
                  Create Karaoke
                </>
              )}
            </button>
          </div>
        </div>

        {/* Processing Status */}
        {isProcessing && <ProcessingStatus />}

        {/* Karaoke Player */}
        {processedData && !isProcessing && (
          <div>
            <KaraokePlayer data={processedData} />
          </div>
        )}

        {/* Features Section */}
        {!processedData && !isProcessing && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-16">
            <FeatureCard
              icon={<SparklesIcon className="w-8 h-8" />}
              title="AI-Powered Processing"
              description="Advanced algorithms for perfect vocal isolation and lyrics synchronization"
              color="purple"
            />
            <FeatureCard
              icon={<MicrophoneIcon className="w-8 h-8" />}
              title="Studio Quality"
              description="Professional-grade audio processing maintaining original quality"
              color="blue"
            />
            <FeatureCard
              icon={<VideoCameraIcon className="w-8 h-8" />}
              title="Multiple Formats"
              description="Support for YouTube, MP3, MP4, and various audio/video formats"
              color="pink"
            />
          </div>
        )}
      </div>
    </main>
  )
}