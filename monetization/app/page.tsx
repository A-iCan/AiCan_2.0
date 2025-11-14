import PricingCard, { PricingTier } from '../components/PricingCard'
import FeatureList from '../components/FeatureList'

const pricingTiers: PricingTier[] = [
  {
    name: 'Starter',
    price: 49,
    tasks: 5,
    features: [
      'PR reviews',
      'Basic documentation',
      'Code quality checks',
      'Bug detection'
    ],
    support: 'Email support'
  },
  {
    name: 'Pro',
    price: 199,
    tasks: 50,
    features: [
      'All Starter features',
      'Test generation',
      'Advanced documentation',
      'Bug fixes with tests',
      'Priority queue'
    ],
    support: 'Slack support',
    highlighted: true
  },
  {
    name: 'Enterprise',
    price: 999,
    tasks: 300,
    features: [
      'All Pro features',
      'Custom workflows',
      'Dedicated support engineer',
      'SLA guarantee',
      'On-premise deployment'
    ],
    support: 'Dedicated support'
  }
]

export default function Home() {
  return (
    <main className="min-h-screen">
      {/* Hero Section */}
      <section className="bg-gradient-to-br from-blue-50 to-indigo-100 py-20 px-4">
        <div className="max-w-6xl mx-auto text-center">
          <h1 className="text-5xl md:text-6xl font-bold text-gray-900 mb-6">
            Ship Faster with AI Agent Teams
          </h1>
          <p className="text-xl md:text-2xl text-gray-700 mb-8 max-w-3xl mx-auto">
            Automate code reviews, testing, documentation, and bug fixes with Google Gemini AI.
            Your team stays in control.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <button className="bg-primary text-white px-8 py-4 rounded-lg text-lg font-semibold hover:bg-secondary transition-colors shadow-lg">
              Start Free Trial
            </button>
            <button className="bg-white text-primary px-8 py-4 rounded-lg text-lg font-semibold hover:bg-gray-50 transition-colors shadow-lg border-2 border-primary">
              View Pricing
            </button>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 px-4 bg-gray-50">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-4xl font-bold text-center text-gray-900 mb-4">
            AI-Powered Development Acceleration
          </h2>
          <p className="text-xl text-center text-gray-600 mb-12 max-w-2xl mx-auto">
            10x faster development with coordinated AI agents and human expertise
          </p>
          <FeatureList />
        </div>
      </section>

      {/* Pricing Section */}
      <section className="py-20 px-4">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-4xl font-bold text-center text-gray-900 mb-4">
            Simple, Transparent Pricing
          </h2>
          <p className="text-xl text-center text-gray-600 mb-12">
            Choose the plan that fits your team size and workflow
          </p>
          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            {pricingTiers.map((tier, index) => (
              <PricingCard key={index} tier={tier} />
            ))}
          </div>
        </div>
      </section>

      {/* Social Proof Section */}
      <section className="py-20 px-4 bg-gray-50">
        <div className="max-w-4xl mx-auto">
          <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">
            Trusted by Development Teams
          </h2>
          <div className="grid md:grid-cols-2 gap-8">
            <div className="bg-white p-8 rounded-lg shadow-md">
              <p className="text-lg text-gray-700 mb-4 italic">
                "Reduced PR review time by 80%. Our team can focus on building features instead of reviewing code."
              </p>
              <p className="text-gray-600">— Beta Customer</p>
            </div>
            <div className="bg-white p-8 rounded-lg shadow-md">
              <p className="text-lg text-gray-700 mb-4 italic">
                "Generated 1000+ tests in first week. Test coverage went from 40% to 85%."
              </p>
              <p className="text-gray-600">— Beta Customer</p>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 px-4 bg-gradient-to-br from-primary to-secondary text-white">
        <div className="max-w-4xl mx-auto text-center">
          <h2 className="text-4xl font-bold mb-4">
            Start Your Free 14-Day Trial
          </h2>
          <p className="text-xl mb-8">
            No credit card required. Full access to all features.
          </p>
          <button className="bg-white text-primary px-8 py-4 rounded-lg text-lg font-semibold hover:bg-gray-100 transition-colors shadow-lg">
            Get Started Now
          </button>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-4 bg-gray-900 text-gray-400 text-center">
        <p>© 2025 AI DevForce. Powered by Google Gemini AI.</p>
      </footer>
    </main>
  )
}
