
'use client'

import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'

export default function Pricing() {
  const { data: session } = useSession()
  const router = useRouter()

  const handleSubscribe = async (priceId: string) => {
    if (!session) {
      router.push('/api/auth/signin')
      return
    }

    const res = await fetch('/api/stripe/checkout', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ priceId }),
    })

    const { url } = await res.json()
    if (url) {
      router.push(url)
    }
  }

  return (
    <div className="flex flex-col items-center justify-center min-h-screen py-2">
      <h1 className="text-4xl font-bold">Pricing</h1>
      <div className="flex flex-wrap justify-center mt-8">
        <div className="w-full max-w-sm p-4 bg-white rounded-lg shadow-md m-4">
          <h2 className="text-2xl font-bold text-center">Free</h2>
          <p className="mt-4 text-center text-gray-600">Free forever</p>
          <button className="w-full mt-4 px-4 py-2 font-bold text-white bg-gray-500 rounded cursor-not-allowed">
            Current Plan
          </button>
        </div>
        <div className="w-full max-w-sm p-4 bg-white rounded-lg shadow-md m-4">
          <h2 className="text-2xl font-bold text-center">Pro</h2>
          <p className="mt-4 text-center text-gray-600">$10/month</p>
          <button
            onClick={() => handleSubscribe('price_123')}
            className="w-full mt-4 px-4 py-2 font-bold text-white bg-blue-500 rounded hover:bg-blue-700"
          >
            Subscribe
          </button>
        </div>
        <div className="w-full max-w-sm p-4 bg-white rounded-lg shadow-md m-4">
          <h2 className="text-2xl font-bold text-center">Premium</h2>
          <p className="mt-4 text-center text-gray-600">$20/month</p>
          <button
            onClick={() => handleSubscribe('price_456')}
            className="w-full mt-4 px-4 py-2 font-bold text-white bg-blue-500 rounded hover:bg-blue-700"
          >
            Subscribe
          </button>
        </div>
      </div>
    </div>
  )
}
