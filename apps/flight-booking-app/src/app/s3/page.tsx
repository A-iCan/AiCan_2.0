'use client';

import React, { useState } from 'react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import S3CommunityTreasury from '../../components/S3CommunityTreasury';
import S2LaneRouter from '../../components/S2LaneRouter';
import { Home, Heart, Layers, BarChart3, Users, Globe, TrendingUp } from 'lucide-react';
import Link from 'next/link';

interface SystemMetrics {
  s3FundsRaised: number;
  s2Accuracy: number;
  activeProjects: number;
  globalReach: number;
}

export default function S3Dashboard() {
  const [metrics] = useState<SystemMetrics>({
    s3FundsRaised: 125680,
    s2Accuracy: 95.2,
    activeProjects: 47,
    globalReach: 156
  });

  const [impactStats] = useState({
    culturesPreserved: 89,
    stewardEarnings: 342600,
    storiesShared: 1247,
    travelersSatisfied: 8932
  });

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <Link href="/" className="flex items-center space-x-2 text-blue-600 hover:text-blue-700">
                <Home size={20} />
                <span>← Back to AiCan Fly</span>
              </Link>
            </div>
            <div className="text-center">
              <h1 className="text-3xl font-bold text-gray-900">S³ Platform</h1>
              <p className="text-gray-600">Street Story Stewardship</p>
            </div>
            <div className="flex items-center space-x-4">
              <Badge variant="secondary" className="bg-green-100 text-green-800">
                Live System
              </Badge>
              <div className="text-right">
                <div className="text-sm text-gray-600">System Accuracy</div>
                <div className="font-bold text-green-600">{metrics.s2Accuracy}%</div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        
        {/* Overview Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Community Funds</CardTitle>
              <Heart className="h-4 w-4 text-red-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-green-600">
                ${metrics.s3FundsRaised.toLocaleString()}
              </div>
              <p className="text-xs text-muted-foreground">
                15% of every booking
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">S² Accuracy</CardTitle>
              <BarChart3 className="h-4 w-4 text-blue-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-blue-600">
                {metrics.s2Accuracy}%
              </div>
              <p className="text-xs text-muted-foreground">
                Across all lanes
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Active Projects</CardTitle>
              <Users className="h-4 w-4 text-purple-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-purple-600">
                {metrics.activeProjects}
              </div>
              <p className="text-xs text-muted-foreground">
                Cultural preservation
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Global Reach</CardTitle>
              <Globe className="h-4 w-4 text-orange-500" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-orange-600">
                {metrics.globalReach}
              </div>
              <p className="text-xs text-muted-foreground">
                Communities supported
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Impact Summary */}
        <Card className="mb-8 bg-gradient-to-r from-green-50 to-blue-50 border-green-200">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="text-green-600" size={24} />
              Global Impact Summary
            </CardTitle>
            <CardDescription>
              Real-time metrics showing the positive impact of responsible travel through AiCan Fly
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
              <div className="text-center">
                <div className="text-2xl font-bold text-green-600 mb-1">{impactStats.culturesPreserved}</div>
                <div className="text-sm text-gray-600">Cultures Preserved</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-blue-600 mb-1">${impactStats.stewardEarnings.toLocaleString()}</div>
                <div className="text-sm text-gray-600">Steward Earnings</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-purple-600 mb-1">{impactStats.storiesShared.toLocaleString()}</div>
                <div className="text-sm text-gray-600">Stories Shared</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-orange-600 mb-1">{impactStats.travelersSatisfied.toLocaleString()}</div>
                <div className="text-sm text-gray-600">Travelers Reached</div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Tabs for S³ Components */}
        <Tabs defaultValue="treasury" className="w-full">
          <TabsList className="grid w-full grid-cols-3 mb-8">
            <TabsTrigger value="treasury" className="flex items-center gap-2">
              <Heart size={16} />
              Community Treasury
            </TabsTrigger>
            <TabsTrigger value="lanes" className="flex items-center gap-2">
              <Layers size={16} />
              S² Lane System  
            </TabsTrigger>
            <TabsTrigger value="analytics" className="flex items-center gap-2">
              <BarChart3 size={16} />
              System Analytics
            </TabsTrigger>
          </TabsList>
          
          <TabsContent value="treasury" className="space-y-4">
            <S3CommunityTreasury />
          </TabsContent>
          
          <TabsContent value="lanes" className="space-y-4">
            <S2LaneRouter />
          </TabsContent>
          
          <TabsContent value="analytics" className="space-y-4">
            <div className="grid md:grid-cols-2 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle>Revenue Allocation Transparency</CardTitle>
                  <CardDescription>How your booking fees create positive impact</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex justify-between items-center">
                      <span>Platform Operations (70%)</span>
                      <div className="flex items-center gap-2">
                        <div className="w-24 bg-gray-200 rounded-full h-2">
                          <div className="bg-blue-500 h-2 rounded-full" style={{ width: '70%' }}></div>
                        </div>
                        <span className="text-sm">$70</span>
                      </div>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span>Community Treasury (15%)</span>
                      <div className="flex items-center gap-2">
                        <div className="w-24 bg-gray-200 rounded-full h-2">
                          <div className="bg-green-500 h-2 rounded-full" style={{ width: '15%' }}></div>
                        </div>
                        <span className="text-sm">$15</span>
                      </div>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span>Direct Steward Tips (10%)</span>
                      <div className="flex items-center gap-2">
                        <div className="w-24 bg-gray-200 rounded-full h-2">
                          <div className="bg-purple-500 h-2 rounded-full" style={{ width: '10%' }}></div>
                        </div>
                        <span className="text-sm">$10</span>
                      </div>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span>Platform Development (5%)</span>
                      <div className="flex items-center gap-2">
                        <div className="w-24 bg-gray-200 rounded-full h-2">
                          <div className="bg-yellow-500 h-2 rounded-full" style={{ width: '5%' }}></div>
                        </div>
                        <span className="text-sm">$5</span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="mt-6 p-4 bg-green-50 rounded-lg">
                    <p className="text-sm text-green-700">
                      <strong>25% of every booking</strong> directly supports local communities and culture preservation.
                    </p>
                  </div>
                </CardContent>
              </Card>
              
              <Card>
                <CardHeader>
                  <CardTitle>System Performance Metrics</CardTitle>
                  <CardDescription>Real-time S² lane performance analysis</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex justify-between items-center">
                      <span>Communication Lane</span>
                      <div className="flex items-center gap-2">
                        <div className="text-sm text-green-600 font-medium">94.2%</div>
                        <div className="w-16 bg-gray-200 rounded-full h-2">
                          <div className="bg-green-500 h-2 rounded-full" style={{ width: '94.2%' }}></div>
                        </div>
                      </div>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span>Collaboration Lane</span>
                      <div className="flex items-center gap-2">
                        <div className="text-sm text-green-600 font-medium">91.8%</div>
                        <div className="w-16 bg-gray-200 rounded-full h-2">
                          <div className="bg-green-500 h-2 rounded-full" style={{ width: '91.8%' }}></div>
                        </div>
                      </div>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span>Coordination Lane</span>
                      <div className="flex items-center gap-2">
                        <div className="text-sm text-green-600 font-medium">96.5%</div>
                        <div className="w-16 bg-gray-200 rounded-full h-2">
                          <div className="bg-green-500 h-2 rounded-full" style={{ width: '96.5%' }}></div>
                        </div>
                      </div>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span>Synergy Lane</span>
                      <div className="flex items-center gap-2">
                        <div className="text-sm text-green-600 font-medium">98.1%</div>
                        <div className="w-16 bg-gray-200 rounded-full h-2">
                          <div className="bg-green-500 h-2 rounded-full" style={{ width: '98.1%' }}></div>
                        </div>
                      </div>
                    </div>
                  </div>
                  
                  <div className="mt-6 p-4 bg-blue-50 rounded-lg">
                    <p className="text-sm text-blue-700">
                      <strong>Average system accuracy:</strong> {metrics.s2Accuracy}% across all intelligent routing lanes.
                    </p>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>
        </Tabs>

        {/* Call to Action */}
        <Card className="mt-8 bg-gradient-to-r from-blue-600 to-purple-600 text-white border-0">
          <CardContent className="p-8 text-center">
            <h2 className="text-2xl font-bold mb-4">Experience Responsible Travel</h2>
            <p className="text-lg mb-6 opacity-90">
              Every flight you book through AiCan Fly contributes to preserving authentic local cultures and supporting community stewards worldwide.
            </p>
            <Link href="/" className="inline-block">
              <button className="bg-white text-blue-600 hover:bg-gray-100 px-8 py-3 rounded-lg font-semibold transition-colors">
                Book Your Next Flight →
              </button>
            </Link>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}