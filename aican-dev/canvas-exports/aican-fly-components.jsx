// AiCan Fly React Components - Ready for Ultra AI Studio
import React, { useState } from 'react';

// Main App Component
const AiCanFlyApp = () => {
  const [searchMode, setSearchMode] = useState('departure');
  const [searchData, setSearchData] = useState({
    from: '',
    to: '',
    departDate: '',
    returnDate: ''
  });

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      <HeroSection />
      <SearchSection searchMode={searchMode} setSearchMode={setSearchMode} />
      <FeaturesSection />
      <ResultsSection />
      <Footer />
    </div>
  );
};

// Header Component
const Header = () => (
  <header className="bg-gradient-to-r from-purple-600 to-purple-800 text-white">
    <nav className="container mx-auto px-6 py-4">
      <div className="flex justify-between items-center">
        <div className="text-2xl font-bold">✈️ AiCan Fly</div>
        <div className="space-x-6">
          <a href="#search" className="hover:text-purple-200">Search</a>
          <a href="#features" className="hover:text-purple-200">Features</a>
          <a href="#about" className="hover:text-purple-200">About</a>
        </div>
      </div>
    </nav>
  </header>
);

// Hero Section Component
const HeroSection = () => (
  <section className="bg-gradient-to-r from-purple-600 to-purple-800 text-white py-16">
    <div className="container mx-auto px-6 text-center">
      <h1 className="text-5xl font-bold mb-4">AI-Powered Flight Discovery</h1>
      <p className="text-xl mb-8 max-w-2xl mx-auto">
        Find the perfect flights with intelligent search, virtual interlining, and real-time optimization.
      </p>
      <button className="bg-white text-purple-600 px-8 py-3 rounded-lg font-semibold hover:bg-gray-100 transition">
        Start Searching
      </button>
    </div>
  </section>
);

// Search Section Component
const SearchSection = ({ searchMode, setSearchMode }) => (
  <section className="py-16">
    <div className="container mx-auto px-6">
      <div className="max-w-4xl mx-auto bg-white rounded-xl shadow-lg p-8">
        <h2 className="text-3xl font-bold text-center mb-8">Intelligent Flight Search</h2>

        {/* Mode Toggle */}
        <div className="flex justify-center mb-8">
          <div className="bg-gray-100 p-1 rounded-lg">
            <button
              className={`px-6 py-2 rounded-md ${searchMode === 'departure' ? 'bg-purple-600 text-white' : 'text-gray-600'}`}
              onClick={() => setSearchMode('departure')}
            >
              Departure Time
            </button>
            <button
              className={`px-6 py-2 rounded-md ${searchMode === 'arrival' ? 'bg-purple-600 text-white' : 'text-gray-600'}`}
              onClick={() => setSearchMode('arrival')}
            >
              Arrival Time
            </button>
          </div>
        </div>

        <SearchForm mode={searchMode} />
      </div>
    </div>
  </section>
);

// Search Form Component
const SearchForm = ({ mode }) => (
  <div>
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
      <InputField label="From" placeholder="SFO" />
      <InputField label="To" placeholder="LAX" />
      <InputField label={mode === 'departure' ? 'Depart' : 'Arrive By'} type="date" />
      <InputField label="Return" type="date" />
    </div>

    <button className="w-full bg-purple-600 text-white py-3 rounded-lg font-semibold hover:bg-purple-700 transition">
      🔍 Search Flights with AI
    </button>
  </div>
);

// Input Field Component
const InputField = ({ label, type = 'text', placeholder }) => (
  <div>
    <label className="block text-sm font-medium mb-2">{label}</label>
    <input
      type={type}
      placeholder={placeholder}
      className="w-full p-3 border rounded-lg focus:ring-2 focus:ring-purple-500"
    />
  </div>
);

export default AiCanFlyApp;
