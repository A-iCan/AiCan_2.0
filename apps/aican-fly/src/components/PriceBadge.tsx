'use client'

import React from 'react'
import { CurrencyDollarIcon, SparklesIcon } from '@heroicons/react/24/outline'

interface PriceBadgeProps {
  price: number
  currency?: string
  className?: string
  variant?: 'default' | 'gradient' | 'outline' | 'premium' | 'deal'
  size?: 'sm' | 'md' | 'lg' | 'xl'
  originalPrice?: number
  discount?: number
  showIcon?: boolean
  animated?: boolean
}

export default function PriceBadge({ 
  price, 
  currency = 'USD', 
  className = '',
  variant = 'default',
  size = 'md',
  originalPrice,
  discount,
  showIcon = false,
  animated = false
}: PriceBadgeProps) {
  
  // V0 Optimized: Enhanced price formatting with better visual hierarchy
  const formatPrice = (amount: number) => {
    const formatter = new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: currency,
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    })
    return formatter.format(amount)
  }

  // V0 Optimized: Dynamic styling based on variant for better visual customization
  const getVariantClasses = () => {
    const variants = {
      default: 'bg-blue-100 text-blue-800 border border-blue-200',
      gradient: 'bg-gradient-to-r from-blue-600 to-purple-600 text-white shadow-lg border-0',
      outline: 'bg-transparent text-blue-600 border-2 border-blue-500 hover:bg-blue-50',
      premium: 'bg-gradient-to-r from-yellow-500 to-orange-500 text-white shadow-xl border-0',
      deal: 'bg-gradient-to-r from-green-500 to-emerald-600 text-white shadow-lg border-0 animate-pulse'
    }
    return variants[variant]
  }

  // V0 Optimized: Size variations for flexible design integration
  const getSizeClasses = () => {
    const sizes = {
      sm: 'px-2 py-1 text-xs',
      md: 'px-3 py-1 text-sm',
      lg: 'px-4 py-2 text-base',
      xl: 'px-6 py-3 text-lg'
    }
    return sizes[size]
  }

  // V0 Optimized: Animation classes for enhanced user experience
  const getAnimationClasses = () => {
    return animated ? 'transform transition-all duration-300 hover:scale-105 hover:shadow-lg' : ''
  }

  const baseClasses = `inline-flex items-center rounded-full font-bold ${getSizeClasses()} ${getVariantClasses()} ${getAnimationClasses()}`

  return (
    <div className="flex items-center space-x-2">
      {/* V0 Optimized: Main price badge with enhanced visual appeal */}
      <span className={`${baseClasses} ${className}`}>
        {showIcon && (
          <CurrencyDollarIcon className={`${size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'} mr-1`} />
        )}
        {formatPrice(price)}
        
        {/* V0 Optimized: Premium indicator for special deals */}
        {variant === 'premium' && (
          <SparklesIcon className={`${size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'} ml-1 animate-pulse`} />
        )}
      </span>

      {/* V0 Optimized: Original price and discount display */}
      {originalPrice && originalPrice > price && (
        <div className="flex flex-col items-start">
          <span className="text-xs text-gray-500 line-through">
            {formatPrice(originalPrice)}
          </span>
          {discount && (
            <span className="text-xs font-bold text-green-600">
              -{discount}% OFF
            </span>
          )}
        </div>
      )}

      {/* V0 Optimized: Deal indicator for special offers */}
      {variant === 'deal' && (
        <div className="bg-red-500 text-white px-2 py-1 rounded-full text-xs font-bold animate-bounce">
          DEAL
        </div>
      )}
    </div>
  )
}
