// AiCan Fly Service Worker - Production PWA Support with Golden Signals
const APP_VERSION = '1.0.0'
const CACHE_NAME = `aican-fly-v${APP_VERSION}`
const CACHE_STATIC = `aican-fly-static-v${APP_VERSION}`
const CACHE_DYNAMIC = `aican-fly-dynamic-v${APP_VERSION}`

// Performance tracking for Golden Signals
const performanceMetrics = {
  requests: 0,
  cacheHits: 0,
  networkRequests: 0,
  errors: 0,
  startTime: Date.now()
}

const urlsToCache = [
  '/',
  '/manifest.json',
  '/purchase/success',
  '/purchase/cancel',
  '/icons/icon-192x192.png',
  '/icons/icon-512x512.png',
  '/icons/icon-72x72.png',
  '/offline'
]

// Production security headers
const securityHeaders = {
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'X-XSS-Protection': '1; mode=block',
  'Referrer-Policy': 'strict-origin-when-cross-origin'
}

// Install event
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => {
        console.log('AiCan Fly: Cache opened')
        return cache.addAll(urlsToCache)
      })
      .catch((error) => {
        console.error('AiCan Fly: Cache install failed:', error)
      })
  )
  self.skipWaiting()
})

// Enhanced fetch event with Golden Signals tracking and production optimizations
self.addEventListener('fetch', (event) => {
  const startTime = performance.now()
  performanceMetrics.requests++
  
  // Skip non-GET requests and chrome-extension requests
  if (event.request.method !== 'GET' || event.request.url.startsWith('chrome-extension://')) {
    return
  }
  
  // Handle API requests with monitoring
  if (event.request.url.includes('/api/')) {
    event.respondWith(handleApiRequest(event.request, startTime))
    return
  }
  
  // Handle static resources with caching strategy
  if (isStaticResource(event.request.url)) {
    event.respondWith(handleStaticResource(event.request, startTime))
    return
  }
  
  // Handle navigation requests
  if (event.request.mode === 'navigate') {
    event.respondWith(handleNavigationRequest(event.request, startTime))
    return
  }
  
  // Default: network first, then cache
  event.respondWith(handleDefaultRequest(event.request, startTime))
})

// API request handler with Golden Signals monitoring
async function handleApiRequest(request, startTime) {
  try {
    performanceMetrics.networkRequests++
    
    const response = await fetch(request)
    const duration = performance.now() - startTime
    
    // Send performance metrics to Golden Signals monitoring
    if (response.ok) {
      sendMetricsToGoldenSignals('api_request', {
        endpoint: new URL(request.url).pathname,
        duration: duration,
        status: response.status,
        cache_hit: false
      })
    } else {
      performanceMetrics.errors++
    }
    
    // Add security headers to API responses
    const newResponse = new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: {
        ...Object.fromEntries(response.headers.entries()),
        ...securityHeaders,
        'SW-Cache': 'bypass',
        'SW-Version': APP_VERSION
      }
    })
    
    return newResponse
    
  } catch (error) {
    performanceMetrics.errors++
    console.error('API request failed:', error)
    
    // Return offline response for API failures
    return new Response(JSON.stringify({
      error: 'Service temporarily unavailable',
      code: 'OFFLINE_API',
      timestamp: new Date().toISOString()
    }), {
      status: 503,
      headers: {
        'Content-Type': 'application/json',
        ...securityHeaders
      }
    })
  }
}

// Static resource handler with cache-first strategy
async function handleStaticResource(request, startTime) {
  try {
    const cachedResponse = await caches.match(request, { cacheName: CACHE_STATIC })
    
    if (cachedResponse) {
      performanceMetrics.cacheHits++
      const duration = performance.now() - startTime
      
      sendMetricsToGoldenSignals('static_resource', {
        url: request.url,
        duration: duration,
        cache_hit: true
      })
      
      return cachedResponse
    }
    
    // Not in cache, fetch from network
    performanceMetrics.networkRequests++
    const networkResponse = await fetch(request)
    const duration = performance.now() - startTime
    
    if (networkResponse.ok) {
      // Cache the response
      const cache = await caches.open(CACHE_STATIC)
      await cache.put(request, networkResponse.clone())
      
      sendMetricsToGoldenSignals('static_resource', {
        url: request.url,
        duration: duration,
        cache_hit: false
      })
    }
    
    return networkResponse
    
  } catch (error) {
    performanceMetrics.errors++
    
    // Try to serve from cache on network failure
    const cachedResponse = await caches.match(request)
    return cachedResponse || new Response('Resource not available offline', { status: 503 })
  }
}

// Navigation request handler
async function handleNavigationRequest(request, startTime) {
  try {
    performanceMetrics.networkRequests++
    const networkResponse = await fetch(request)
    const duration = performance.now() - startTime
    
    if (networkResponse.ok) {
      // Cache successful navigation responses
      const cache = await caches.open(CACHE_DYNAMIC)
      await cache.put(request, networkResponse.clone())
      
      sendMetricsToGoldenSignals('navigation', {
        url: request.url,
        duration: duration,
        cache_hit: false
      })
    }
    
    return networkResponse
    
  } catch (error) {
    performanceMetrics.errors++
    
    // Try cached version first
    const cachedResponse = await caches.match(request)
    if (cachedResponse) {
      performanceMetrics.cacheHits++
      return cachedResponse
    }
    
    // Show offline page with enhanced UX
    return new Response(getOfflinePage(), {
      headers: { 
        'Content-Type': 'text/html',
        ...securityHeaders 
      }
    })
  }
}

// Default request handler
async function handleDefaultRequest(request, startTime) {
  try {
    const networkResponse = await fetch(request)
    const duration = performance.now() - startTime
    
    if (networkResponse.ok) {
      const cache = await caches.open(CACHE_DYNAMIC)
      await cache.put(request, networkResponse.clone())
    }
    
    return networkResponse
    
  } catch (error) {
    performanceMetrics.errors++
    
    const cachedResponse = await caches.match(request)
    return cachedResponse || new Response('Not available offline', { status: 503 })
  }
}

// Check if URL is a static resource
function isStaticResource(url) {
  return /\.(css|js|png|jpg|jpeg|gif|svg|woff|woff2|ttf|ico)$/i.test(url) ||
         url.includes('/icons/') ||
         url.includes('/images/')
}

// Send performance metrics to Golden Signals monitoring
function sendMetricsToGoldenSignals(type, data) {
  // Send metrics to the main thread for Golden Signals processing
  self.clients.matchAll().then(clients => {
    clients.forEach(client => {
      client.postMessage({
        type: 'SW_METRICS',
        payload: {
          metric_type: type,
          timestamp: Date.now(),
          data: data,
          service_worker_version: APP_VERSION
        }
      })
    })
  })
}

// Enhanced offline page
function getOfflinePage() {
  return `
    <!DOCTYPE html>
    <html lang="en">
      <head>
        <meta charset="utf-8">
        <title>AiCan Fly - Offline</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <meta name="theme-color" content="#7c3aed">
        <style>
          :root {
            --primary: #7c3aed;
            --primary-dark: #5b21b6;
            --bg-dark: #0f172a;
            --bg-purple: #581c87;
            --text-light: #a1a1aa;
          }
          * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
          }
          body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, var(--bg-dark) 0%, var(--bg-purple) 50%, var(--bg-dark) 100%);
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            text-align: center;
            line-height: 1.6;
          }
          .container {
            max-width: 480px;
            padding: 2rem;
            animation: fadeIn 0.6s ease-out;
          }
          @keyframes fadeIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
          }
          .icon {
            font-size: 4rem;
            margin-bottom: 1.5rem;
            animation: bounce 2s infinite;
          }
          @keyframes bounce {
            0%, 20%, 50%, 80%, 100% { transform: translateY(0); }
            40% { transform: translateY(-10px); }
            60% { transform: translateY(-5px); }
          }
          .title {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 1rem;
            background: linear-gradient(135deg, var(--primary), #ec4899);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
          }
          .subtitle {
            font-size: 1.1rem;
            color: var(--text-light);
            margin-bottom: 2rem;
          }
          .actions {
            display: flex;
            gap: 1rem;
            justify-content: center;
            flex-wrap: wrap;
          }
          .button {
            background: linear-gradient(135deg, var(--primary) 0%, #ec4899 100%);
            color: white;
            border: none;
            padding: 1rem 2rem;
            border-radius: 0.75rem;
            font-weight: 600;
            font-size: 1rem;
            cursor: pointer;
            transition: all 0.3s ease;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
          }
          .button:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(124, 58, 237, 0.3);
          }
          .button-secondary {
            background: transparent;
            border: 2px solid var(--primary);
          }
          .status {
            margin-top: 2rem;
            padding: 1rem;
            background: rgba(255, 255, 255, 0.05);
            border-radius: 0.5rem;
            font-size: 0.9rem;
            color: var(--text-light);
          }
          .metrics {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 0.5rem;
            margin-top: 1rem;
          }
          .metric {
            padding: 0.5rem;
            background: rgba(255, 255, 255, 0.05);
            border-radius: 0.375rem;
            font-size: 0.8rem;
          }
          .metric-value {
            font-weight: 600;
            color: var(--primary);
          }
        </style>
      </head>
      <body>
        <div class="container">
          <div class="icon">🚀</div>
          <h1 class="title">AiCan Fly</h1>
          <p class="subtitle">
            You're currently offline, but your development sprint continues! 
            Check your connection and get back to building amazing AI apps.
          </p>
          
          <div class="actions">
            <button class="button" onclick="window.location.reload()">
              🔄 Try Again
            </button>
            <a href="/" class="button button-secondary">
              🏠 Home
            </a>
          </div>
          
          <div class="status">
            <div><strong>Service Worker Status:</strong> Active (v${APP_VERSION})</div>
            <div><strong>Cache Status:</strong> Available for offline browsing</div>
            <div class="metrics">
              <div class="metric">
                <div>Requests</div>
                <div class="metric-value" id="requests">${performanceMetrics.requests}</div>
              </div>
              <div class="metric">
                <div>Cache Hits</div>
                <div class="metric-value" id="cache-hits">${performanceMetrics.cacheHits}</div>
              </div>
              <div class="metric">
                <div>Network</div>
                <div class="metric-value" id="network">${performanceMetrics.networkRequests}</div>
              </div>
              <div class="metric">
                <div>Errors</div>
                <div class="metric-value" id="errors">${performanceMetrics.errors}</div>
              </div>
            </div>
          </div>
        </div>
        
        <script>
          // Auto-retry connection
          let retryCount = 0;
          const maxRetries = 3;
          
          function checkConnection() {
            if (navigator.onLine && retryCount < maxRetries) {
              retryCount++;
              setTimeout(() => {
                window.location.reload();
              }, 1000);
            }
          }
          
          // Listen for online/offline events
          window.addEventListener('online', checkConnection);
          
          // Auto-retry every 30 seconds
          setInterval(() => {
            if (navigator.onLine) {
              checkConnection();
            }
          }, 30000);
        </script>
      </body>
    </html>
  `
}

// Enhanced activate event with multi-cache management
self.addEventListener('activate', (event) => {
  event.waitUntil(
    Promise.all([
      // Clean up old caches
      caches.keys().then((cacheNames) => {
        return Promise.all(
          cacheNames.map((cacheName) => {
            // Keep current version caches
            if (![CACHE_NAME, CACHE_STATIC, CACHE_DYNAMIC].includes(cacheName)) {
              console.log('🧹 AiCan Fly: Deleting old cache:', cacheName)
              return caches.delete(cacheName)
            }
          })
        )
      }),
      // Initialize performance monitoring
      initializePerformanceMonitoring()
    ])
  )
  
  // Take control of all pages immediately
  self.clients.claim()
  
  console.log('✅ AiCan Fly Service Worker activated successfully!')
})

// Initialize performance monitoring
async function initializePerformanceMonitoring() {
  // Send startup metrics
  sendMetricsToGoldenSignals('service_worker_startup', {
    version: APP_VERSION,
    timestamp: Date.now(),
    caches: [CACHE_NAME, CACHE_STATIC, CACHE_DYNAMIC]
  })
}

// Background sync for offline purchases
self.addEventListener('sync', (event) => {
  if (event.tag === 'purchase-sync') {
    event.waitUntil(syncPurchases())
  }
})

async function syncPurchases() {
  try {
    // Sync any offline purchase data when back online
    const cache = await caches.open(CACHE_NAME)
    const offlinePurchases = await cache.match('/offline-purchases')
    
    if (offlinePurchases) {
      const purchases = await offlinePurchases.json()
      
      for (const purchase of purchases) {
        try {
          await fetch('/api/purchase/sync', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify(purchase)
          })
        } catch (error) {
          console.error('Failed to sync purchase:', error)
        }
      }
      
      // Clear synced purchases
      await cache.delete('/offline-purchases')
    }
  } catch (error) {
    console.error('Purchase sync failed:', error)
  }
}

// Push notifications for sprint updates
self.addEventListener('push', (event) => {
  const options = {
    body: event.data?.text() || 'Your AI app sprint has an update!',
    icon: '/icons/icon-192x192.png',
    badge: '/icons/icon-72x72.png',
    tag: 'sprint-update',
    actions: [
      {
        action: 'view',
        title: 'View Sprint'
      },
      {
        action: 'dismiss',
        title: 'Dismiss'
      }
    ]
  }

  event.waitUntil(
    self.registration.showNotification('AiCan Fly Sprint Update', options)
  )
})

// Notification click handler
self.addEventListener('notificationclick', (event) => {
  event.notification.close()

  if (event.action === 'view') {
    event.waitUntil(
      clients.openWindow('/?sprint=active')
    )
  }
})

console.log('AiCan Fly Service Worker loaded successfully!')