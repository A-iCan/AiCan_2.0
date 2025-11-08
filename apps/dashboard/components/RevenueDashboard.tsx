/**
 * Revenue Dashboard Component
 *
 * Real-time KPI display for:
 * - YouTube views, CTR, RPM
 * - Gumroad sales, conversion rate
 * - 30-day & annual projections
 * - Smart alerts
 */

import React, { useEffect, useState } from 'react';
import { formatMetricsForDashboard, RevenueMetrics } from '../lib/revenue-metrics';

interface RevenueDashboardProps {
  refreshIntervalMs?: number;
  targetRevenue?: number;
}

export function RevenueDashboard({
  refreshIntervalMs = 300000, // 5 minutes
  targetRevenue = 100000,
}: RevenueDashboardProps) {
  const [metrics, setMetrics] = useState<RevenueMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  // Fetch revenue metrics
  const fetchMetrics = async () => {
    try {
      setLoading(true);
      const response = await fetch(
        `/api/revenue-dashboard?youtube_channel_id=${process.env.NEXT_PUBLIC_YOUTUBE_CHANNEL_ID}`
      );

      if (!response.ok) {
        throw new Error(`Failed to fetch metrics: ${response.statusText}`);
      }

      const data = await response.json();
      setMetrics(data.consolidated || {});
      setLastUpdated(new Date());
      setError(null);
    } catch (err: any) {
      setError(err.message);
      console.error('Failed to fetch revenue metrics:', err);
    } finally {
      setLoading(false);
    }
  };

  // Fetch on mount and set interval
  useEffect(() => {
    fetchMetrics();
    const interval = setInterval(fetchMetrics, refreshIntervalMs);
    return () => clearInterval(interval);
  }, [refreshIntervalMs]);

  if (loading && !metrics) {
    return (
      <div className="dashboard-container loading">
        <div className="spinner">Loading revenue metrics...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard-container error">
        <div className="error-message">
          <h3>⚠️ Error Loading Metrics</h3>
          <p>{error}</p>
          <p className="help-text">
            Check that YOUTUBE_REFRESH_TOKEN and GUMROAD_API_TOKEN are configured
            in environment variables.
          </p>
          <button onClick={fetchMetrics}>Retry</button>
        </div>
      </div>
    );
  }

  const formatted = metrics ? formatMetricsForDashboard(metrics) : null;

  return (
    <div className="dashboard-container">
      {/* Header */}
      <div className="dashboard-header">
        <h1>💰 Revenue Dashboard</h1>
        <div className="last-updated">
          Last updated: {lastUpdated?.toLocaleTimeString()}
        </div>
      </div>

      {/* Summary Cards */}
      <div className="summary-grid">
        {/* Revenue 30-day */}
        <div className="card summary-card revenue-card">
          <div className="card-icon">📈</div>
          <div className="card-content">
            <h3>Revenue (30d)</h3>
            <div className="metric-value">
              {formatted?.summary.revenue_30d}
            </div>
            <div className="metric-subtext">
              Projected Annual: {formatted?.summary.projected_annual}
            </div>
          </div>
        </div>

        {/* Milestone Progress */}
        <div className="card summary-card milestone-card">
          <div className="card-icon">🎯</div>
          <div className="card-content">
            <h3>Milestone Progress</h3>
            <div className="progress-bar">
              <div
                className="progress-fill"
                style={{
                  width: `${Math.min(
                    (metrics?.combined.milestone_progress.percent_complete || 0) / 100,
                    1
                  ) * 100}%`,
                }}
              ></div>
            </div>
            <div className="metric-value">
              {formatted?.summary.milestone_progress}
            </div>
          </div>
        </div>

        {/* Integration Status */}
        <div className="card summary-card status-card">
          <div className="card-icon">🔗</div>
          <div className="card-content">
            <h3>Integration Status</h3>
            <div className="status-badge">
              {metrics?.combined.total_revenue_30d_usd > 0
                ? '🟢 CONNECTED'
                : '🔴 PENDING'}
            </div>
            <div className="metric-subtext">
              YouTube & Gumroad APIs active
            </div>
          </div>
        </div>
      </div>

      {/* YouTube Metrics */}
      <section className="metrics-section">
        <h2>📺 YouTube Metrics</h2>
        <div className="metrics-grid">
          <div className="metric-box">
            <div className="metric-label">Views (30d)</div>
            <div className="metric-value">
              {formatted?.youtube.views_30d?.toLocaleString()}
            </div>
          </div>
          <div className="metric-box">
            <div className="metric-label">RPM</div>
            <div className="metric-value">{formatted?.youtube.rpm}</div>
          </div>
          <div className="metric-box">
            <div className="metric-label">Estimated Earnings</div>
            <div className="metric-value">{formatted?.youtube.earnings}</div>
          </div>
        </div>
      </section>

      {/* Gumroad Metrics */}
      <section className="metrics-section">
        <h2>🛒 Gumroad Metrics</h2>
        <div className="metrics-grid">
          <div className="metric-box">
            <div className="metric-label">Sales (30d)</div>
            <div className="metric-value">{formatted?.gumroad.sales_30d}</div>
          </div>
          <div className="metric-box">
            <div className="metric-label">Revenue</div>
            <div className="metric-value">{formatted?.gumroad.revenue}</div>
          </div>
          <div className="metric-box">
            <div className="metric-label">Conversion Rate</div>
            <div className="metric-value">{formatted?.gumroad.conversion}</div>
          </div>
        </div>
      </section>

      {/* Alerts */}
      {formatted?.alerts && formatted.alerts.length > 0 && (
        <section className="alerts-section">
          <h2>🔔 Alerts & Recommendations</h2>
          <div className="alerts-list">
            {formatted.alerts.map((alert, idx) => (
              <div key={idx} className={`alert alert-${alert.severity.toLowerCase()}`}>
                <div className="alert-message">{alert.message}</div>
                <div className="alert-action">{alert.recommended_action}</div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Footer */}
      <div className="dashboard-footer">
        <button onClick={fetchMetrics} className="refresh-button">
          🔄 Refresh Now
        </button>
        <div className="footer-text">
          Real-time revenue tracking via YouTube Analytics + Gumroad API
        </div>
      </div>

      {/* Styles */}
      <style jsx>{`
        .dashboard-container {
          padding: 20px;
          max-width: 1400px;
          margin: 0 auto;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }

        .dashboard-container.loading {
          display: flex;
          justify-content: center;
          align-items: center;
          height: 400px;
        }

        .dashboard-container.error {
          padding: 40px;
        }

        .error-message {
          background: #fee;
          border: 1px solid #fcc;
          border-radius: 8px;
          padding: 20px;
          color: #c00;
        }

        .dashboard-header {
          margin-bottom: 30px;
        }

        .dashboard-header h1 {
          margin: 0;
          font-size: 28px;
          color: #333;
        }

        .last-updated {
          font-size: 12px;
          color: #999;
          margin-top: 5px;
        }

        .summary-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
          gap: 20px;
          margin-bottom: 30px;
        }

        .card {
          background: white;
          border-radius: 8px;
          border: 1px solid #eee;
          padding: 20px;
          box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
          transition: all 0.2s ease;
        }

        .card:hover {
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }

        .summary-card {
          display: flex;
          align-items: center;
          gap: 15px;
        }

        .card-icon {
          font-size: 32px;
        }

        .card-content {
          flex: 1;
        }

        .card-content h3 {
          margin: 0;
          font-size: 14px;
          color: #666;
          text-transform: uppercase;
          letter-spacing: 0.5px;
        }

        .metric-value {
          font-size: 24px;
          font-weight: bold;
          color: #333;
          margin: 5px 0;
        }

        .metric-subtext {
          font-size: 12px;
          color: #999;
        }

        .progress-bar {
          width: 100%;
          height: 8px;
          background: #eee;
          border-radius: 4px;
          margin: 10px 0;
          overflow: hidden;
        }

        .progress-fill {
          height: 100%;
          background: linear-gradient(90deg, #4CAF50, #8BC34A);
          transition: width 0.3s ease;
        }

        .status-badge {
          font-size: 16px;
          font-weight: bold;
          margin: 5px 0;
        }

        .metrics-section {
          margin-bottom: 30px;
        }

        .metrics-section h2 {
          font-size: 18px;
          margin: 0 0 15px 0;
          color: #333;
        }

        .metrics-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 15px;
        }

        .metric-box {
          background: #f9f9f9;
          border: 1px solid #eee;
          border-radius: 6px;
          padding: 15px;
        }

        .metric-label {
          font-size: 12px;
          color: #999;
          text-transform: uppercase;
          margin-bottom: 8px;
        }

        .metric-box .metric-value {
          font-size: 20px;
          color: #2196F3;
        }

        .alerts-section {
          background: #fffef0;
          border-left: 4px solid #ff9800;
          padding: 20px;
          border-radius: 6px;
          margin-bottom: 20px;
        }

        .alerts-section h2 {
          margin: 0 0 15px 0;
          font-size: 18px;
        }

        .alerts-list {
          display: flex;
          flex-direction: column;
          gap: 10px;
        }

        .alert {
          padding: 12px;
          border-radius: 4px;
          font-size: 14px;
        }

        .alert-critical {
          background: #fee;
          border-left: 3px solid #f44;
          color: #c00;
        }

        .alert-warning {
          background: #ffeaa7;
          border-left: 3px solid #ff9800;
          color: #cc6600;
        }

        .alert-info {
          background: #e1f5fe;
          border-left: 3px solid #2196F3;
          color: #01579b;
        }

        .alert-message {
          font-weight: 500;
          margin-bottom: 4px;
        }

        .alert-action {
          font-size: 12px;
          opacity: 0.8;
        }

        .dashboard-footer {
          margin-top: 30px;
          padding-top: 20px;
          border-top: 1px solid #eee;
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .refresh-button {
          padding: 10px 20px;
          background: #2196F3;
          color: white;
          border: none;
          border-radius: 4px;
          cursor: pointer;
          font-size: 14px;
        }

        .refresh-button:hover {
          background: #1976D2;
        }

        .footer-text {
          font-size: 12px;
          color: #999;
        }
      `}</style>
    </div>
  );
}

export default RevenueDashboard;
