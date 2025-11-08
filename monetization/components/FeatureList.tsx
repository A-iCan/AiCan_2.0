const features = [
  {
    icon: '🔍',
    title: 'Automated PR Reviews',
    description: 'Gemini AI reviews every pull request for quality, security, and performance issues'
  },
  {
    icon: '🧪',
    title: 'Test Generation',
    description: '80%+ code coverage automatically generated with comprehensive test suites'
  },
  {
    icon: '📚',
    title: 'Documentation',
    description: 'API docs, usage examples, and guides created on-demand for your codebase'
  },
  {
    icon: '🐛',
    title: 'Bug Fixes',
    description: 'Root cause analysis, fix implementation, and regression tests in minutes'
  },
  {
    icon: '⚡',
    title: 'Code Quality',
    description: 'SOLID principles enforcement and refactoring recommendations'
  }
]

export default function FeatureList() {
  return (
    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8 max-w-6xl mx-auto">
      {features.map((feature, index) => (
        <div key={index} className="bg-white rounded-lg p-6 shadow-md hover:shadow-xl transition-shadow">
          <div className="text-4xl mb-4">{feature.icon}</div>
          <h3 className="text-xl font-bold mb-2 text-gray-900">{feature.title}</h3>
          <p className="text-gray-600">{feature.description}</p>
        </div>
      ))}
    </div>
  )
}
