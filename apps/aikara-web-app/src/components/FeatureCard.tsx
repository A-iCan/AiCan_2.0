'use client'

import { motion } from 'framer-motion'
import { ReactNode } from 'react'

interface FeatureCardProps {
  icon: ReactNode
  title: string
  description: string
  color: 'purple' | 'blue' | 'pink'
}

export default function FeatureCard({ icon, title, description, color }: FeatureCardProps) {
  const colorClasses = {
    purple: 'from-purple-600 to-purple-800 group-hover:from-purple-700 group-hover:to-purple-900',
    blue: 'from-blue-600 to-blue-800 group-hover:from-blue-700 group-hover:to-blue-900',
    pink: 'from-pink-600 to-pink-800 group-hover:from-pink-700 group-hover:to-pink-900',
  }

  const iconColors = {
    purple: 'text-purple-400',
    blue: 'text-blue-400',
    pink: 'text-pink-400',
  }

  return (
    <motion.div
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
      className="group relative overflow-hidden rounded-2xl glass p-6 cursor-pointer"
    >
      <div className={`absolute inset-0 bg-gradient-to-br ${colorClasses[color]} opacity-10 group-hover:opacity-20 transition-opacity duration-300`} />
      
      <div className="relative z-10">
        <div className={`inline-flex p-3 rounded-lg bg-gray-800/50 mb-4 ${iconColors[color]}`}>
          {icon}
        </div>
        
        <h3 className="text-xl font-semibold mb-2">{title}</h3>
        <p className="text-gray-400 text-sm">{description}</p>
      </div>
      
      <div className="absolute bottom-0 right-0 w-32 h-32 bg-gradient-to-br from-transparent to-white/5 rounded-tl-full" />
    </motion.div>
  )
}