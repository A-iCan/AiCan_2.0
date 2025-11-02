/**
 * Loading Spinner Component
 * Following Google Material Design loading patterns
 */

'use client'

interface LoadingSpinnerProps {
  size?: 'small' | 'medium' | 'large'
  className?: string
}

export function LoadingSpinner({ size = 'medium', className = '' }: LoadingSpinnerProps) {
  const sizeClasses = {
    small: 'w-4 h-4',
    medium: 'w-8 h-8',
    large: 'w-12 h-12'
  }

  return (
    <div className={`inline-block animate-spin rounded-full border-2 border-solid border-primary-600 border-r-transparent ${sizeClasses[size]} ${className}`} />
  )
}