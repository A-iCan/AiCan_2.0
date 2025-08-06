'use client'

import { motion } from 'framer-motion'
import { useState, useEffect } from 'react'

const steps = [
  { id: 'download', label: 'Downloading media', icon: '📥' },
  { id: 'extract', label: 'Extracting audio', icon: '🎵' },
  { id: 'vocals', label: 'Removing vocals', icon: '🎤' },
  { id: 'lyrics', label: 'Processing lyrics', icon: '📝' },
  { id: 'sync', label: 'Synchronizing', icon: '🔄' },
  { id: 'render', label: 'Creating karaoke', icon: '🎬' },
]

export default function ProcessingStatus() {
  const [currentStep, setCurrentStep] = useState(0)
  const [progress, setProgress] = useState(0)

  useEffect(() => {
    const interval = setInterval(() => {
      setProgress((prev) => {
        if (prev >= 100) {
          setCurrentStep((step) => (step + 1) % steps.length)
          return 0
        }
        return prev + 2
      })
    }, 100)

    return () => clearInterval(interval)
  }, [])

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass rounded-2xl p-8 mb-8"
    >
      <h3 className="text-xl font-semibold mb-6 text-center">Processing Your Karaoke</h3>
      
      <div className="space-y-4">
        {steps.map((step, index) => {
          const isActive = index === currentStep
          const isComplete = index < currentStep
          
          return (
            <motion.div
              key={step.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: index * 0.1 }}
              className={`flex items-center gap-4 p-4 rounded-lg transition-all duration-300 ${
                isActive ? 'bg-purple-900/30 border border-purple-500/50' : 
                isComplete ? 'bg-green-900/20' : 'bg-gray-800/30'
              }`}
            >
              <div className={`text-2xl ${isActive ? 'animate-bounce' : ''}`}>
                {step.icon}
              </div>
              
              <div className="flex-1">
                <div className="flex items-center justify-between mb-1">
                  <span className={`font-medium ${
                    isActive ? 'text-purple-300' : 
                    isComplete ? 'text-green-300' : 'text-gray-400'
                  }`}>
                    {step.label}
                  </span>
                  
                  {isActive && (
                    <span className="text-sm text-purple-300">{progress}%</span>
                  )}
                  
                  {isComplete && (
                    <span className="text-green-400">✓</span>
                  )}
                </div>
                
                {isActive && (
                  <div className="w-full bg-gray-700 rounded-full h-2 overflow-hidden">
                    <motion.div
                      className="h-full bg-gradient-to-r from-purple-500 to-blue-500"
                      initial={{ width: 0 }}
                      animate={{ width: `${progress}%` }}
                      transition={{ duration: 0.1 }}
                    />
                  </div>
                )}
              </div>
            </motion.div>
          )
        })}
      </div>
      
      <div className="mt-6 text-center text-sm text-gray-400">
        <p>This may take a few minutes depending on the file size</p>
        <p className="mt-1">Please don't close this window</p>
      </div>
    </motion.div>
  )
}