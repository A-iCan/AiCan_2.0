// AiCan Fly Service Worker - PWA Support
const CACHE_NAME = 'aican-fly-v1.0.0'
const urlsToCache = [
  '/',
  '/manifest.json',
  '/purchase/success',
  '/purchase/cancel',
  '/icons/icon-192x192.png',
  '/icons/icon-512x512.png'
]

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

// Fetch event - Network first, then cache
self.addEventListener('fetch', (event) => {
  // Skip non-GET requests
  if (event.request.method !== 'GET') return

  // Skip API calls for now (they need fresh data)
  if (event.request.url.includes('/api/')) {
    return fetch(event.request)
  }

  event.respondWith(
    fetch(event.request)
      .then((response) => {
        // Check if we received a valid response
        if (!response || response.status !== 200 || response.type !== 'basic') {
          return response
        }

        // Clone the response for caching
        const responseToCache = response.clone()

        caches.open(CACHE_NAME)
          .then((cache) => {
            cache.put(event.request, responseToCache)
          })

        return response
      })
      .catch(() => {
        // Network failed, try cache
        return caches.match(event.request)
          .then((response) => {
            if (response) {
              return response
            }

            // If not in cache and this is a navigation request, show offline page
            if (event.request.mode === 'navigate') {
              return new Response(`
                <!DOCTYPE html>
                <html>
                  <head>
                    <title>AiCan Fly - Offline</title>
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <style>
                      body {
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                        background: linear-gradient(135deg, #0f172a 0%, #581c87 50%, #0f172a 100%);
                        color: white;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        min-height: 100vh;
                        margin: 0;
                        text-align: center;
                      }
                      .container {
                        max-width: 400px;
                        padding: 2rem;
                      }
                      .icon {
                        font-size: 4rem;
                        margin-bottom: 1rem;
                      }
                      .title {
                        font-size: 2rem;
                        font-weight: bold;
                        margin-bottom: 1rem;
                      }
                      .message {
                        color: #a1a1aa;
                        margin-bottom: 2rem;
                      }
                      .button {
                        background: linear-gradient(135deg, #7c3aed 0%, #ec4899 100%);
                        color: white;
                        border: none;
                        padding: 0.75rem 1.5rem;
                        border-radius: 0.5rem;
                        font-weight: bold;
                        cursor: pointer;
                        transition: transform 0.2s;
                      }
                      .button:hover {
                        transform: scale(1.05);
                      }
                    </style>
                  </head>
                  <body>
                    <div class="container">
                      <div class="icon">🚀</div>
                      <h1 class="title">AiCan Fly</h1>
                      <p class="message">
                        You're offline, but your sprint continues!
                        Check your connection and try again.
                      </p>
                      <button class="button" onclick="window.location.reload()">
                        Try Again
                      </button>
                    </div>
                  </body>
                </html>
              `, {
                headers: { 'Content-Type': 'text/html' }
              })
            }

            return new Response('Offline', { status: 503 })
          })
      })
  )
})

// Activate event
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames.map((cacheName) => {
          if (cacheName !== CACHE_NAME) {
            console.log('AiCan Fly: Deleting old cache:', cacheName)
            return caches.delete(cacheName)
          }
        })
      )
    })
  )
  self.clients.claim()
})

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
