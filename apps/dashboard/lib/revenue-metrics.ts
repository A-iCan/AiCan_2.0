/**
 * Revenue Metrics Collection & KPI Calculations
 *
 * Provides real-time KPI tracking for:
 * - YouTube CTR/RPM
 * - Gumroad conversion rate
 * - 30-day revenue projections
 * - Milestone alerts
 */

export interface RevenueMetrics {
  timestamp: string;
  youtube: {
    views_24h: number;
    views_7d: number;
    views_30d: number;
    watch_time_hours: number;
    average_view_duration: number;
    ctr_percent: number;
    rpm_usd: number;
    estimated_earnings_30d: number;
  };
  gumroad: {
    sales_24h: number;
    sales_7d: number;
    sales_30d: number;
    revenue_24h_usd: number;
    revenue_7d_usd: number;
    revenue_30d_usd: number;
    conversion_rate_percent: number;
    average_order_value_usd: number;
  };
  combined: {
    total_revenue_30d_usd: number;
    projected_revenue_90d_usd: number;
    projected_annual_usd: number;
    roi_percent: number;
    milestone_progress: {
      target_30d: number;
      current_30d: number;
      percent_complete: number;
    };
  };
  alerts: Array<{
    severity: 'INFO' | 'WARNING' | 'CRITICAL';
    message: string;
    recommended_action: string;
  }>;
}

/**
 * Calculate KPI metrics from raw YouTube + Gumroad data
 */
export function calculateRevenueKPIs(
  youtubeStats: any,
  gumroadStats: any,
  targetRevenue30d: number = 100000
): RevenueMetrics {
  const now = new Date();
  const thirtyDaysAgo = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
  const ninetyDaysAgo = new Date(now.getTime() - 90 * 24 * 60 * 60 * 1000);

  // YouTube metrics (mocked for now - would come from YouTube Analytics API)
  const youtubeMetrics = {
    views_24h: youtubeStats?.views_24h || 0,
    views_7d: youtubeStats?.views_7d || 0,
    views_30d: youtubeStats?.views_30d || 0,
    watch_time_hours: youtubeStats?.watch_time_hours || 0,
    average_view_duration: youtubeStats?.avg_duration_seconds || 0,
    ctr_percent: youtubeStats?.ctr_percent || 0,
    rpm_usd: youtubeStats?.rpm_usd || 5.0, // YouTube average RPM: $5-10/1000 views
    estimated_earnings_30d: calculateYoutubeRevenue(youtubeStats?.views_30d || 0),
  };

  // Gumroad metrics
  const gumroadMetrics = {
    sales_24h: gumroadStats?.sales_24h || 0,
    sales_7d: gumroadStats?.sales_7d || 0,
    sales_30d: gumroadStats?.sales_30d || 0,
    revenue_24h_usd: gumroadStats?.revenue_24h || 0,
    revenue_7d_usd: gumroadStats?.revenue_7d || 0,
    revenue_30d_usd: gumroadStats?.revenue_30d || 0,
    conversion_rate_percent: calculateGumroadConversion(
      gumroadStats?.impressions || 0,
      gumroadStats?.sales_30d || 0
    ),
    average_order_value_usd:
      (gumroadStats?.revenue_30d || 0) / Math.max(gumroadStats?.sales_30d || 1, 1),
  };

  // Combined KPIs
  const totalRevenue30d =
    youtubeMetrics.estimated_earnings_30d + gumroadMetrics.revenue_30d_usd;
  const projectedRevenue90d = totalRevenue30d * 3; // Linear projection
  const projectedAnnual = totalRevenue30d * 12;

  // Alerts
  const alerts = generateRevenueAlerts(
    youtubeMetrics,
    gumroadMetrics,
    totalRevenue30d,
    targetRevenue30d
  );

  return {
    timestamp: now.toISOString(),
    youtube: youtubeMetrics,
    gumroad: gumroadMetrics,
    combined: {
      total_revenue_30d_usd: totalRevenue30d,
      projected_revenue_90d_usd: projectedRevenue90d,
      projected_annual_usd: projectedAnnual,
      roi_percent: calculateROI(projectedAnnual),
      milestone_progress: {
        target_30d: targetRevenue30d,
        current_30d: totalRevenue30d,
        percent_complete: (totalRevenue30d / targetRevenue30d) * 100,
      },
    },
    alerts,
  };
}

/**
 * Calculate YouTube estimated revenue from view count
 * Based on average RPM: $5-10 per 1000 views
 */
function calculateYoutubeRevenue(views: number): number {
  const rpm = 5.0; // Conservative: $5 per 1000 views
  return (views / 1000) * rpm;
}

/**
 * Calculate Gumroad conversion rate
 */
function calculateGumroadConversion(impressions: number, sales: number): number {
  if (impressions === 0) return 0;
  return (sales / impressions) * 100;
}

/**
 * Calculate ROI on annual basis
 */
function calculateROI(annualRevenue: number): number {
  // Assuming ~$2000 annual infrastructure cost
  const infrastructureCost = 2000;
  return ((annualRevenue - infrastructureCost) / infrastructureCost) * 100;
}

/**
 * Generate alerts based on revenue metrics
 */
function generateRevenueAlerts(
  youtube: any,
  gumroad: any,
  totalRevenue: number,
  targetRevenue: number
): Array<{ severity: 'INFO' | 'WARNING' | 'CRITICAL'; message: string; recommended_action: string }> {
  const alerts = [];

  // Alert 1: Milestone progress
  const percentComplete = (totalRevenue / targetRevenue) * 100;
  if (percentComplete >= 100) {
    alerts.push({
      severity: 'INFO',
      message: `🎉 Revenue milestone hit: $${totalRevenue.toFixed(2)} / $${targetRevenue.toFixed(2)}`,
      recommended_action: 'Update target milestone to $300k+',
    });
  } else if (percentComplete >= 50) {
    alerts.push({
      severity: 'INFO',
      message: `📈 Revenue at ${percentComplete.toFixed(1)}% of target`,
      recommended_action: 'Maintain current strategy; scale content production',
    });
  } else if (percentComplete < 20) {
    alerts.push({
      severity: 'WARNING',
      message: `⚠️ Revenue progress slow: ${percentComplete.toFixed(1)}% of target`,
      recommended_action: 'Increase marketing spend; test new content formats',
    });
  }

  // Alert 2: YouTube CTR concern
  if (youtube.ctr_percent < 3) {
    alerts.push({
      severity: 'WARNING',
      message: `CTR low: ${youtube.ctr_percent.toFixed(2)}% (target: 3-5%)`,
      recommended_action: 'Test different thumbnails; improve title clickability',
    });
  }

  // Alert 3: Gumroad conversion
  if (gumroad.conversion_rate_percent < 1 && gumroad.sales_30d > 0) {
    alerts.push({
      severity: 'WARNING',
      message: `Gumroad conversion rate low: ${gumroad.conversion_rate_percent.toFixed(2)}%`,
      recommended_action: 'Improve product page copy; test pricing tiers',
    });
  }

  // Alert 4: No sales in 7 days
  if (gumroad.sales_7d === 0) {
    alerts.push({
      severity: 'CRITICAL',
      message: `⚠️ No Gumroad sales in 7 days`,
      recommended_action: 'Launch promotional campaign; check product availability',
    });
  }

  return alerts;
}

/**
 * Export format for metrics dashboard
 */
export function formatMetricsForDashboard(metrics: RevenueMetrics) {
  return {
    summary: {
      revenue_30d: `$${metrics.combined.total_revenue_30d_usd.toFixed(2)}`,
      projected_annual: `$${metrics.combined.projected_annual_usd.toFixed(2)}`,
      milestone_progress: `${Math.min(metrics.combined.milestone_progress.percent_complete, 100).toFixed(1)}%`,
    },
    youtube: {
      views_30d: metrics.youtube.views_30d,
      rpm: `$${metrics.youtube.rpm_usd.toFixed(2)}`,
      earnings: `$${metrics.youtube.estimated_earnings_30d.toFixed(2)}`,
    },
    gumroad: {
      sales_30d: metrics.gumroad.sales_30d,
      revenue: `$${metrics.gumroad.revenue_30d_usd.toFixed(2)}`,
      conversion: `${metrics.gumroad.conversion_rate_percent.toFixed(2)}%`,
    },
    alerts: metrics.alerts,
  };
}
