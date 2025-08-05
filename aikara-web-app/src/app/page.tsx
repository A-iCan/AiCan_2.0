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
  const [processingMethod, setProcessingMethod] = useState('enhanced')

  const handleProcess = async () => {
    if (!url && !uploadFile) {
      toast.error('Please provide a YouTube URL or upload a file')
      return
    }

    setIsProcessing(true)
    setProcessedData(null)

    try {
      // Enhanced input validation
      if (url) {
        const youtubeRegex = /^(https?:\/\/)?(www\.)?(youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/)/
        if (!youtubeRegex.test(url)) {
          toast.error('Please enter a valid YouTube URL')
          return
        }
      }

      toast.loading('Starting karaoke processing...', { id: 'process-toast' })

      // Select processing endpoint based on method
      const endpoint = processingMethod === 'uvr' ? '/api/process-uvr' : 
                      processingMethod === 'professional' ? '/api/process-professional' : 
                      '/api/process-edge';

      // Process the audio/video
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          url: url || undefined,
          quality: 'excellent',
          language: 'vi',
          method: processingMethod
        }),
      })

      const data = await response.json()

      if (data.success) {
        toast.success('Audio processing complete!', { id: 'process-toast' })
        
        // Fetch Vietnamese lyrics if URL is provided
        let vietnameseLyrics = null
        if (url) {
          try {
            toast.loading('Loading Vietnamese lyrics...', { id: 'lyrics-toast' })
            const videoIdMatch = url.match(/(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})/)
            if (videoIdMatch) {
              const lyricsResult = await getVietnameseLyrics(videoIdMatch[1], {
                title: data.metadata?.title,
                dialect: 'north',
                includeTones: true
              })
              if (lyricsResult.success) {
                vietnameseLyrics = lyricsResult.lyrics
                toast.success('Vietnamese lyrics loaded successfully!', { id: 'lyrics-toast' })
              } else {
                toast.dismiss('lyrics-toast')
                console.warn('Vietnamese lyrics not available:', lyricsResult.error)
              }
            }
          } catch (error) {
            toast.dismiss('lyrics-toast')
            console.warn('Vietnamese lyrics loading failed:', error)
            // Don't fail the entire process if lyrics fail
          }
        }

        setProcessedData({
          ...data,
          vietnameseLyrics
        })
        toast.success('🎤 Karaoke ready! Enjoy your singing experience!', { duration: 5000 })
      } else {
        // Enhanced error messages
        let errorMessage = data.error || 'Processing failed'
        if (data.error?.includes('Invalid URL')) {
          errorMessage = 'Invalid YouTube URL. Please check the link and try again.'
        } else if (data.error?.includes('Rate limit')) {
          errorMessage = 'Too many requests. Please wait a moment and try again.'
        } else if (data.error?.includes('unavailable')) {
          errorMessage = 'Video is unavailable or private. Please try a different video.'
        } else if (data.error?.includes('timeout')) {
          errorMessage = 'Processing took too long. Please try with a shorter video.'
        }
        
        toast.error(errorMessage, { id: 'process-toast', duration: 8000 })
        
        // Provide helpful suggestions
        if (data.error?.includes('timeout') || data.error?.includes('large')) {
          toast('💡 Tip: Try with a shorter video (under 5 minutes) for better results', {
            icon: '💡',
            duration: 6000
          })
        }
      }
    } catch (error) {
      console.error('Processing error:', error)
      
      // Network-specific error handling
      if (error instanceof TypeError && error.message.includes('fetch')) {
        toast.error('Network error. Please check your connection and try again.', { 
          id: 'process-toast',
          duration: 6000 
        })
      } else if (error instanceof Error && error.message.includes('timeout')) {
        toast.error('Request timed out. Please try again with a shorter video.', { 
          id: 'process-toast',
          duration: 6000 
        })
      } else {
        toast.error('An unexpected error occurred. Please try again.', { 
          id: 'process-toast',
          duration: 6000 
        })
      }
      
      // Show retry suggestion after error
      setTimeout(() => {
        toast('🔄 You can try again or contact support if the issue persists', {
          icon: '🔄',
          duration: 5000
        })
      }, 2000)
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

            {/* Processing Method Selector */}
            <div className="space-y-3">
              <label className="block text-sm font-medium text-gray-300">
                Processing Method
              </label>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <button
                  onClick={() => setProcessingMethod('enhanced')}
                  className={`p-4 rounded-lg border-2 transition-all ${
                    processingMethod === 'enhanced'
                      ? 'border-purple-500 bg-purple-500/20 text-purple-300'
                      : 'border-gray-600 bg-gray-700/50 text-gray-300 hover:border-gray-500'
                  }`}
                  disabled={isProcessing}
                >
                  <div className="text-left">
                    <div className="font-semibold">Enhanced (Default)</div>
                    <div className="text-xs opacity-75">Fast, good quality</div>
                  </div>
                </button>
                <button
                  onClick={() => setProcessingMethod('professional')}
                  className={`p-4 rounded-lg border-2 transition-all ${
                    processingMethod === 'professional'
                      ? 'border-blue-500 bg-blue-500/20 text-blue-300'
                      : 'border-gray-600 bg-gray-700/50 text-gray-300 hover:border-gray-500'
                  }`}
                  disabled={isProcessing}
                >
                  <div className="text-left">
                    <div className="font-semibold">Professional</div>
                    <div className="text-xs opacity-75">Best quality, slower</div>
                  </div>
                </button>
                <button
                  onClick={() => setProcessingMethod('uvr')}
                  className={`p-4 rounded-lg border-2 transition-all ${
                    processingMethod === 'uvr'
                      ? 'border-green-500 bg-green-500/20 text-green-300'
                      : 'border-gray-600 bg-gray-700/50 text-gray-300 hover:border-gray-500'
                  }`}
                  disabled={isProcessing}
                >
                  <div className="text-left">
                    <div className="font-semibold">UVR5</div>
                    <div className="text-xs opacity-75">Ultimate quality</div>
                  </div>
                </button>
              </div>
            </div>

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