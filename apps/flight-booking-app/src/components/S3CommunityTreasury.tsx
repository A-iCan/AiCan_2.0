'use client';

import React, { useState, useEffect } from 'react';
import { Heart, MapPin, Users, TrendingUp, Award, Globe } from 'lucide-react';

interface CommunityMetrics {
  totalFundsRaised: number;
  activeProjects: number;
  communitiesSupported: number;
  stewardsEarned: number;
  impactScore: number;
}

interface CulturalProject {
  id: string;
  title: string;
  location: string;
  description: string;
  fundingGoal: number;
  currentFunding: number;
  category: 'heritage' | 'artisan' | 'festival' | 'education';
  steward: {
    name: string;
    local: string;
  };
}

export const S3CommunityTreasury: React.FC = () => {
  const [metrics, setMetrics] = useState<CommunityMetrics>({
    totalFundsRaised: 45680,
    activeProjects: 23,
    communitiesSupported: 156,
    stewardsEarned: 89240,
    impactScore: 94.7
  });

  const [featuredProjects] = useState<CulturalProject[]>([
    {
      id: '1',
      title: 'Preserve Montmartre Street Art',
      location: 'Paris, France',
      description: 'Documenting and preserving the authentic street art culture of historic Montmartre neighborhood through digital archival and community storytelling.',
      fundingGoal: 8500,
      currentFunding: 6240,
      category: 'heritage',
      steward: {
        name: 'Marie Dubois',
        local: 'Local Art Historian'
      }
    },
    {
      id: '2', 
      title: 'Tokyo Ramen Masters Project',
      location: 'Tokyo, Japan',
      description: 'Recording oral histories and traditional recipes from 3rd-generation ramen shop owners before their stories are lost to urbanization.',
      fundingGoal: 12000,
      currentFunding: 8750,
      category: 'artisan',
      steward: {
        name: 'Hiroshi Tanaka',
        local: 'Community Elder'
      }
    },
    {
      id: '3',
      title: 'Día de los Muertos Revival',
      location: 'Oaxaca, Mexico',
      description: 'Supporting traditional artisans and families in maintaining authentic Day of the Dead celebrations against commercialization pressures.',
      fundingGoal: 15000,
      currentFunding: 11200,
      category: 'festival',
      steward: {
        name: 'Carmen Rodriguez',
        local: 'Cultural Keeper'
      }
    }
  ]);

  const [userContribution, setUserContribution] = useState(0);
  
  // Simulate real-time updates
  useEffect(() => {
    const interval = setInterval(() => {
      setMetrics(prev => ({
        ...prev,
        totalFundsRaised: prev.totalFundsRaised + Math.floor(Math.random() * 50),
        stewardsEarned: prev.stewardsEarned + Math.floor(Math.random() * 25)
      }));
    }, 30000); // Update every 30 seconds

    return () => clearInterval(interval);
  }, []);

  const handleContribute = (projectId: string, amount: number) => {
    setUserContribution(prev => prev + amount);
    // In production, this would integrate with Stripe for actual payments
    console.log(`Contributing $${amount} to project ${projectId}`);
  };

  const getCategoryIcon = (category: string) => {
    switch (category) {
      case 'heritage': return <MapPin size={16} className="text-purple-600" />;
      case 'artisan': return <Award size={16} className="text-orange-600" />;
      case 'festival': return <Users size={16} className="text-green-600" />;
      case 'education': return <Globe size={16} className="text-blue-600" />;
      default: return <Heart size={16} className="text-red-600" />;
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0
    }).format(amount);
  };

  return (
    <div className="w-full bg-gradient-to-br from-indigo-50 to-purple-50 p-6 rounded-2xl">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="flex items-center justify-center gap-2 mb-4">
          <Heart className="text-red-500" size={28} />
          <h2 className="text-3xl font-bold text-gray-900">Community Treasury</h2>
        </div>
        <p className="text-lg text-gray-600 max-w-3xl mx-auto">
          Every booking contributes to preserving authentic local cultures. Your travel creates lasting positive impact for the communities you visit.
        </p>
      </div>

      {/* Metrics Dashboard */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
        <div className="bg-white p-4 rounded-lg shadow-sm text-center">
          <div className="text-2xl font-bold text-green-600">{formatCurrency(metrics.totalFundsRaised)}</div>
          <div className="text-sm text-gray-600">Total Raised</div>
        </div>
        <div className="bg-white p-4 rounded-lg shadow-sm text-center">
          <div className="text-2xl font-bold text-blue-600">{metrics.activeProjects}</div>
          <div className="text-sm text-gray-600">Active Projects</div>
        </div>
        <div className="bg-white p-4 rounded-lg shadow-sm text-center">
          <div className="text-2xl font-bold text-purple-600">{metrics.communitiesSupported}</div>
          <div className="text-sm text-gray-600">Communities</div>
        </div>
        <div className="bg-white p-4 rounded-lg shadow-sm text-center">
          <div className="text-2xl font-bold text-orange-600">{formatCurrency(metrics.stewardsEarned)}</div>
          <div className="text-sm text-gray-600">Steward Earnings</div>
        </div>
        <div className="bg-white p-4 rounded-lg shadow-sm text-center">
          <div className="text-2xl font-bold text-red-600">{metrics.impactScore}%</div>
          <div className="text-sm text-gray-600">Impact Score</div>
        </div>
      </div>

      {/* Featured Projects */}
      <div className="mb-8">
        <h3 className="text-2xl font-semibold text-gray-900 mb-6">Featured Cultural Preservation Projects</h3>
        <div className="grid md:grid-cols-3 gap-6">
          {featuredProjects.map((project) => (
            <div key={project.id} className="bg-white rounded-xl shadow-lg overflow-hidden hover:shadow-xl transition-shadow">
              <div className="p-6">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    {getCategoryIcon(project.category)}
                    <span className="text-sm font-medium text-gray-600 capitalize">
                      {project.category}
                    </span>
                  </div>
                  <MapPin size={14} className="text-gray-400" />
                </div>
                
                <h4 className="text-lg font-semibold text-gray-900 mb-2">{project.title}</h4>
                <p className="text-sm text-gray-600 mb-2">{project.location}</p>
                <p className="text-gray-700 text-sm mb-4 line-clamp-3">{project.description}</p>
                
                {/* Steward Info */}
                <div className="bg-gray-50 rounded-lg p-3 mb-4">
                  <div className="flex items-center gap-2">
                    <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-500 rounded-full flex items-center justify-center text-white text-sm font-bold">
                      {project.steward.name.charAt(0)}
                    </div>
                    <div>
                      <p className="font-medium text-sm">{project.steward.name}</p>
                      <p className="text-xs text-gray-600">{project.steward.local}</p>
                    </div>
                  </div>
                </div>

                {/* Progress */}
                <div className="mb-4">
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-600">Progress</span>
                    <span className="font-medium">
                      {formatCurrency(project.currentFunding)} / {formatCurrency(project.fundingGoal)}
                    </span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-gradient-to-r from-green-500 to-blue-500 h-2 rounded-full transition-all duration-300"
                      style={{ width: `${(project.currentFunding / project.fundingGoal) * 100}%` }}
                    />
                  </div>
                  <p className="text-xs text-gray-600 mt-1">
                    {Math.round((project.currentFunding / project.fundingGoal) * 100)}% funded
                  </p>
                </div>

                {/* Action Buttons */}
                <div className="flex gap-2">
                  <button
                    onClick={() => handleContribute(project.id, 25)}
                    className="flex-1 bg-blue-600 hover:bg-blue-700 text-white py-2 px-3 rounded-lg text-sm font-medium transition-colors"
                  >
                    Support $25
                  </button>
                  <button
                    onClick={() => handleContribute(project.id, 50)}
                    className="flex-1 bg-green-600 hover:bg-green-700 text-white py-2 px-3 rounded-lg text-sm font-medium transition-colors"
                  >
                    Support $50
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* User Impact Summary */}
      {userContribution > 0 && (
        <div className="bg-gradient-to-r from-green-500 to-blue-500 text-white p-6 rounded-xl text-center">
          <TrendingUp className="mx-auto mb-2" size={32} />
          <h3 className="text-xl font-bold mb-2">Your Impact Today</h3>
          <p className="text-lg">
            You've contributed <span className="font-bold">{formatCurrency(userContribution)}</span> to cultural preservation!
          </p>
          <p className="text-sm opacity-90 mt-2">
            Thank you for being a responsible traveler and cultural steward.
          </p>
        </div>
      )}

      {/* Transparency Note */}
      <div className="text-center mt-8 p-4 bg-white bg-opacity-50 rounded-lg">
        <p className="text-sm text-gray-600">
          <strong>100% Transparency:</strong> All funds are tracked publicly. 15% of every booking automatically contributes to the Community Treasury.
          <br />
          <a href="#" className="text-blue-600 hover:text-blue-700 underline">
            View full financial dashboard →
          </a>
        </p>
      </div>
    </div>
  );
};

export default S3CommunityTreasury;