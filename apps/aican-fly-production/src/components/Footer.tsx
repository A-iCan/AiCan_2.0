export function Footer() {
  return (
    <footer className="bg-gray-800 text-white py-8 mt-12">
      <div className="container mx-auto px-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div>
            <h3 className="font-bold mb-3">AiCan Fly</h3>
            <p className="text-gray-300">AI-powered flight booking with real purchase capability</p>
          </div>
          <div>
            <h3 className="font-bold mb-3">Features</h3>
            <ul className="text-gray-300 space-y-1">
              <li>Real-time flight search</li>
              <li>Secure payment processing</li>
              <li>AI-powered recommendations</li>
            </ul>
          </div>
          <div>
            <h3 className="font-bold mb-3">Support</h3>
            <ul className="text-gray-300 space-y-1">
              <li>24/7 Customer Service</li>
              <li>Booking Management</li>
              <li>Flight Status Updates</li>
            </ul>
          </div>
        </div>
        <div className="border-t border-gray-700 mt-6 pt-4 text-center text-gray-300">
          <p>&copy; 2025 AiCan Fly. Production deployment via S² Lanes.</p>
        </div>
      </div>
    </footer>
  )
}