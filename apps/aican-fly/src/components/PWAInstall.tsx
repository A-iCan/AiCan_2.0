'use client'

import { useState, useEffect } from 'react'
import { Download, X, Smartphone, Monitor } from 'lucide-react'

interface BeforeInstallPromptEvent extends Event {
  readonly platforms: string[]
  readonly userChoice: Promise<{
    outcome: 'accepted' | 'dismissed'
    platform: string
  }>
  prompt(): Promise<void>
}

export function PWAInstall() {
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null)
  const [showInstallPrompt, setShowInstallPrompt] = useState(false)
  const [isInstallable, setIsInstallable] = useState(false)
  const [isIOS, setIsIOS] = useState(false)
  const [isStandalone, setIsStandalone] = useState(false)

  useEffect(() => {
    // Register service worker
    if ('serviceWorker' in navigator) {
      window.addEventListener('load', async () => {
        try {
          const registration = await navigator.serviceWorker.register('/sw.js')
          console.log('AiCan Fly: SW registered successfully', registration)
          
          // Handle service worker updates
          registration.addEventListener('updatefound', () => {
            const newWorker = registration.installing
            if (newWorker) {
              newWorker.addEventListener('statechange', () => {
                if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                  // New version available, could show update notification
                  console.log('AiCan Fly: New version available!')
                }
              })
            }
          })
        } catch (error) {
          console.log('AiCan Fly: SW registration failed', error)
        }
      })
    }

    // Check if running in standalone mode
    setIsStandalone(window.matchMedia('(display-mode: standalone)').matches || 
                   (window.navigator as any).standalone === true)

    // Detect iOS
    const iOS = /iPad|iPhone|iPod/.test(navigator.userAgent) && !(window as any).MSStream
    setIsIOS(iOS)

    // Handle PWA install prompt
    const handleBeforeInstallPrompt = (e: Event) => {
      e.preventDefault()
      setDeferredPrompt(e as BeforeInstallPromptEvent)
      setIsInstallable(true)
      
      // Show install prompt after a delay (better UX)
      setTimeout(() => {
        setShowInstallPrompt(true)
      }, 3000)
    }

    window.addEventListener('beforeinstallprompt', handleBeforeInstallPrompt)

    // Handle app installed
    const handleAppInstalled = () => {
      console.log('AiCan Fly: PWA was installed')
      setShowInstallPrompt(false)
      setIsInstallable(false)
      setDeferredPrompt(null)
    }

    window.addEventListener('appinstalled', handleAppInstalled)

    return () => {
      window.removeEventListener('beforeinstallprompt', handleBeforeInstallPrompt)
      window.removeEventListener('appinstalled', handleAppInstalled)
    }
  }, [])

  const handleInstallClick = async () => {
    if (!deferredPrompt) return

    try {
      await deferredPrompt.prompt()
      const { outcome } = await deferredPrompt.userChoice
      
      if (outcome === 'accepted') {
        console.log('AiCan Fly: User accepted the install prompt')
      } else {
        console.log('AiCan Fly: User dismissed the install prompt')
      }
      
      setDeferredPrompt(null)
      setShowInstallPrompt(false)
    } catch (error) {
      console.error('AiCan Fly: Install prompt failed', error)
    }
  }

  const handleDismiss = () => {
    setShowInstallPrompt(false)
    // Don't show again for this session
    sessionStorage.setItem('pwa-install-dismissed', 'true')
  }

  // Don't show if already installed, dismissed this session, or not installable
  if (isStandalone || 
      sessionStorage.getItem('pwa-install-dismissed') || 
      (!isInstallable && !isIOS) || 
      !showInstallPrompt) {
    return null
  }

  return (
    <div className="fixed bottom-4 left-4 right-4 z-50 md:left-auto md:right-4 md:w-96">
      <div className="bg-gradient-to-r from-purple-600 to-blue-600 rounded-2xl p-4 shadow-2xl border border-purple-400/20 backdrop-blur">
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-2">
            {isIOS ? <Smartphone className="w-5 h-5 text-white" /> : <Download className="w-5 h-5 text-white" />}
            <h3 className="text-white font-bold text-sm">Install AiCan Fly</h3>
          </div>
          <button
            onClick={handleDismiss}
            className="text-white/70 hover:text-white transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <p className="text-white/90 text-sm mb-4 leading-relaxed">
          Get the full experience! Install AiCan Fly for faster access, offline support, and native app features.
        </p>

        <div className="flex gap-2">
          {isIOS ? (
            <div className="text-xs text-white/80 leading-relaxed">
              <p className="mb-2">To install on iOS:</p>
              <p>1. Tap the Share button <Monitor className="w-3 h-3 inline mx-1" /></p>
              <p>2. Select "Add to Home Screen"</p>
            </div>
          ) : (
            <button
              onClick={handleInstallClick}
              className="flex-1 bg-white/20 hover:bg-white/30 backdrop-blur text-white font-semibold px-4 py-2 rounded-xl transition-all duration-200 text-sm"
            >
              Install App
            </button>
          )}
          <button
            onClick={handleDismiss}
            className="px-4 py-2 text-white/70 hover:text-white text-sm transition-colors"
          >
            Later
          </button>
        </div>
      </div>
    </div>
  )
}

export default PWAInstall