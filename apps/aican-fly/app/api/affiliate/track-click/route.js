export const runtime = 'nodejs'

export async function POST(request) {
  try {
    const data = await request.json()
    
    // Log affiliate click for revenue tracking
    const clickData = {
      platform: data.platform,
      route: data.route,
      price: data.price,
      userId: data.userId,
      timestamp: data.timestamp,
      referrer: data.referrer,
      potentialRevenue: calculateRevenue(data.price, data.platform),
    }

    // In production, save to database
    console.log('Affiliate Click Tracked:', clickData)

    // For now, store in memory or file system for tracking
    // In production, use proper analytics service like Mixpanel, Amplitude, or custom DB
    
    return Response.json({ 
      success: true, 
      tracked: clickData,
      message: 'Affiliate click tracked successfully'
    })
  } catch (error) {
    console.error('Affiliate tracking error:', error)
    return Response.json({ success: false, error: 'Tracking failed' }, { status: 500 })
  }
}

function calculateRevenue(price, platform) {
  const commissionRates = {
    kayak: 0.20,     // 20%
    expedia: 0.25,   // 25%
    skyscanner: 0.15 // 15%
  }
  
  const rate = commissionRates[platform] || 0.20
  return price ? price * rate : 0
}