'use client'

import { useState } from 'react'
import { motion } from 'framer-motion'
import toast from 'react-hot-toast'
import { 
  MusicalNoteIcon, 
  MicrophoneIcon, 
  VideoCameraIcon,
  SparklesIcon,
  PlayIcon,
  CloudArrowUpIcon,
} from '@heroicons/react/24/outline'
import URLInput from '@/components/URLInput'
import ProcessingStatus from '@/components/ProcessingStatus'
import KaraokePlayer from '@/components/KaraokePlayer'
import FeatureCard from '@/components/FeatureCard'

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
      const formData = new FormData()
      
      if (url) {
        formData.append('url', url)
      } else if (uploadFile) {
        formData.append('file', uploadFile)
      }

      // Add processing configuration
      formData.append('config', JSON.stringify({
        preserveQuality: true,
        vocalRemovalStrength: 0.9,
        preserveBackingVocals: true,
        highlightMode: 'syllable'
      }))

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
        setProcessedData(data)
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
        
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-16"
        >
          <div className="text-center">
            <motion.h1 
              className="text-5xl md:text-7xl font-bold mb-6"
              initial={{ scale: 0.8 }}
              animate={{ scale: 1 }}
              transition={{ duration: 0.5 }}
            >
              <span className="gradient-text">AiKara</span>
            </motion.h1>
            
            <motion.p 
              className="text-xl md:text-2xl text-gray-300 mb-8 max-w-3xl mx-auto"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 }}
            >
              Transform any song into a professional karaoke experience with AI-powered vocal removal 
              and real-time lyrics synchronization
            </motion.p>

            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.5 }}
              className="flex flex-wrap justify-center gap-4 mb-12"
            >
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <SparklesIcon className="w-5 h-5 text-purple-400" />
                <span>Vietnamese Lyrics Auto-Correction</span>
              </div>
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <MicrophoneIcon className="w-5 h-5 text-blue-400" />
                <span>Professional Vocal Removal</span>
              </div>
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <VideoCameraIcon className="w-5 h-5 text-pink-400" />
                <span>HD Video Processing</span>
              </div>
            </motion.div>
          </div>
        </motion.div>
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-20">
        {/* Input Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.7 }}
          className="glass rounded-2xl p-8 mb-12"
        >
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
              className="w-full py-4 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 disabled:from-gray-600 disabled:to-gray-700 text-white font-semibold rounded-lg transition-all duration-300 flex items-center justify-center gap-3 neon-pulse"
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
        </motion.div>

        {/* Processing Status */}
        {isProcessing && <ProcessingStatus />}

        {/* Karaoke Player */}
        {processedData && !isProcessing && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5 }}
          >
            <KaraokePlayer data={processedData} />
          </motion.div>
        )}

        {/* Features Section */}
        {!processedData && !isProcessing && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.9 }}
            className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-16"
          >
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
          </motion.div>
        )}
      </div>
    </main>
  )
}