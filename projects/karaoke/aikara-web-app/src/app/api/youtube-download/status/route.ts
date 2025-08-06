import { NextRequest, NextResponse } from 'next/server'
import { getSystemStatus, getResourceUsage, getRecommendedQuality } from '@/lib/resource-manager'

export const runtime = 'edge'

// GET /api/youtube-download/status
// Returns current system resource status and recommendations
export async function GET(request: NextRequest) {
  try {
    const systemStatus = getSystemStatus()
    const resourceUsage = getResourceUsage()
    const recommendedQuality = getRecommendedQuality()

    return NextResponse.json({
      success: true,
      system: {
        status: systemStatus.status,
        recommendedQuality,
        uptime: resourceUsage.processingTimeElapsed,
        totalBytesProcessed: resourceUsage.totalBytesProcessed
      },
      resources: {
        memory: {
          current: resourceUsage.currentMemory,
          peak: resourceUsage.peakMemory,
          limit: systemStatus.limits.maxMemoryUsage,
          percentage: Math.round((resourceUsage.currentMemory / systemStatus.limits.maxMemoryUsage) * 100)
        },
        storage: {
          used: resourceUsage.tmpStorageUsed,
          limit: systemStatus.limits.maxTmpStorage,
          percentage: Math.round((resourceUsage.tmpStorageUsed / systemStatus.limits.maxTmpStorage) * 100)
        },
        downloads: {
          active: resourceUsage.activeDownloads,
          limit: systemStatus.limits.maxConcurrentDownloads,
          percentage: Math.round((resourceUsage.activeDownloads / systemStatus.limits.maxConcurrentDownloads) * 100)
        },
        processing: {
          elapsed: resourceUsage.processingTimeElapsed,
          limit: systemStatus.limits.maxProcessingTime,
          percentage: Math.round((resourceUsage.processingTimeElapsed / systemStatus.limits.maxProcessingTime) * 100)
        }
      },
      limits: systemStatus.limits,
      recommendations: systemStatus.recommendations,
      timestamp: Date.now()
    })

  } catch (error) {
    console.error('Status endpoint error:', error)
    return NextResponse.json(
      { 
        success: false, 
        error: 'Failed to get system status',
        timestamp: Date.now()
      },
      { status: 500 }
    )
  }
}

// POST /api/youtube-download/status/check
// Check if a specific request can be processed
export async function POST(request: NextRequest) {
  try {
    const { duration, quality = 'good' } = await request.json()

    if (!duration || duration <= 0) {
      return NextResponse.json(
        { error: 'Valid duration is required' },
        { status: 400 }
      )
    }

    const systemStatus = getSystemStatus()
    
    // Import resource manager functions
    const { canProcessVideoDuration } = await import('@/lib/resource-manager')
    
    const durationCheck = canProcessVideoDuration(duration, quality as 'draft' | 'good' | 'excellent')
    const recommendedQuality = getRecommendedQuality()

    return NextResponse.json({
      success: true,
      canProcess: durationCheck.allowed,
      reason: durationCheck.reason,
      suggestedAction: durationCheck.suggestedAction,
      recommendedQuality,
      systemStatus: systemStatus.status,
      availableResources: {
        memory: durationCheck.availableMemory,
        storage: durationCheck.availableStorage
      },
      timestamp: Date.now()
    })

  } catch (error) {
    console.error('Status check error:', error)
    return NextResponse.json(
      { 
        success: false, 
        error: 'Failed to check request status' 
      },
      { status: 500 }
    )
  }
}