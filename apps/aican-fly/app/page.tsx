import Link from 'next/link';

export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-16">
        <div className="text-center mb-12">
          <h1 className="text-5xl font-bold text-gray-800 mb-4">
            ✈️ AiCan Fly
          </h1>
          <p className="text-xl text-gray-600">
            Real Flight Booking with Stripe Payments
          </p>
        </div>

        {/* Main SGN-PDX Feature */}
        <div className="max-w-2xl mx-auto mb-8">
          <div className="bg-white rounded-2xl shadow-xl p-8 hover:shadow-2xl transition-shadow">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-3xl font-bold text-gray-800">
                  Ho Chi Minh City
                </h2>
                <p className="text-gray-500">SGN - Tan Son Nhat</p>
              </div>
              <div className="text-4xl">→</div>
              <div className="text-right">
                <h2 className="text-3xl font-bold text-gray-800">
                  Portland
                </h2>
                <p className="text-gray-500">PDX - Portland International</p>
              </div>
            </div>

            <div className="border-t pt-6">
              <p className="text-gray-600 mb-6">
                Find the cheapest flights on this popular trans-Pacific route.
                Real-time pricing with secure Stripe checkout.
              </p>

              <Link href="/search-sgn-pdx">
                <button className="w-full bg-blue-600 text-white px-8 py-4 rounded-lg hover:bg-blue-700 transition-colors text-lg font-semibold">
                  Search Cheapest Flights →
                </button>
              </Link>
            </div>
          </div>
        </div>

        {/* Features Grid */}
        <div className="grid md:grid-cols-3 gap-6 max-w-4xl mx-auto">
          <div className="bg-white rounded-lg p-6 shadow-lg">
            <div className="text-3xl mb-3">💳</div>
            <h3 className="font-semibold text-lg mb-2">Secure Payments</h3>
            <p className="text-gray-600 text-sm">
              Stripe integration with PCI-compliant checkout
            </p>
          </div>

          <div className="bg-white rounded-lg p-6 shadow-lg">
            <div className="text-3xl mb-3">🔄</div>
            <h3 className="font-semibold text-lg mb-2">Auto Refunds</h3>
            <p className="text-gray-600 text-sm">
              Automatic refunds if booking fails after payment
            </p>
          </div>

          <div className="bg-white rounded-lg p-6 shadow-lg">
            <div className="text-3xl mb-3">📱</div>
            <h3 className="font-semibold text-lg mb-2">Real-time Status</h3>
            <p className="text-gray-600 text-sm">
              Live booking status updates with webhook processing
            </p>
          </div>
        </div>

        {/* Status Badge */}
        <div className="text-center mt-12">
          <div className="inline-flex items-center gap-2 bg-green-100 text-green-800 px-4 py-2 rounded-full">
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
            <span className="text-sm font-medium">System Ready for Real Transactions</span>
          </div>
        </div>
      </div>
    </div>
  )
}
