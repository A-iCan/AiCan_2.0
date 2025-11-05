export interface PricingTier {
  name: string
  price: number
  tasks: number
  features: string[]
  support: string
  highlighted?: boolean
}

export default function PricingCard({ tier }: { tier: PricingTier }) {
  return (
    <div className={`rounded-lg p-8 ${tier.highlighted ? 'bg-primary text-white shadow-xl scale-105' : 'bg-white text-gray-900 shadow-md'}`}>
      <h3 className="text-2xl font-bold mb-2">{tier.name}</h3>
      <div className="mb-4">
        <span className="text-4xl font-bold">${tier.price}</span>
        <span className={tier.highlighted ? 'text-gray-200' : 'text-gray-600'}>/month</span>
      </div>
      <p className={`mb-6 ${tier.highlighted ? 'text-gray-200' : 'text-gray-600'}`}>
        {tier.tasks} AI tasks per day
      </p>
      <ul className="space-y-3 mb-8">
        {tier.features.map((feature, index) => (
          <li key={index} className="flex items-start">
            <svg className="w-5 h-5 mr-2 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
            </svg>
            <span>{feature}</span>
          </li>
        ))}
      </ul>
      <p className={`text-sm mb-6 ${tier.highlighted ? 'text-gray-200' : 'text-gray-600'}`}>
        {tier.support}
      </p>
      <button className={`w-full py-3 px-6 rounded-lg font-semibold transition-colors ${
        tier.highlighted
          ? 'bg-white text-primary hover:bg-gray-100'
          : 'bg-primary text-white hover:bg-secondary'
      }`}>
        Start Free Trial
      </button>
    </div>
  )
}
