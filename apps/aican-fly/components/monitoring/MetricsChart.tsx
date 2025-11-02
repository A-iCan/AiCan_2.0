'use client';

import React from 'react';
import { MetricPoint } from '../../lib/monitoring/metrics-collector';

interface MetricsChartProps {
  title: string;
  data: MetricPoint[];
  color: 'blue' | 'green' | 'red' | 'yellow' | 'purple';
  unit?: string;
  height?: number;
}

export const MetricsChart: React.FC<MetricsChartProps> = ({
  title,
  data,
  color,
  unit = '',
  height = 200
}) => {
  const colorClasses = {
    blue: 'stroke-blue-500 fill-blue-100',
    green: 'stroke-green-500 fill-green-100',
    red: 'stroke-red-500 fill-red-100',
    yellow: 'stroke-yellow-500 fill-yellow-100',
    purple: 'stroke-purple-500 fill-purple-100'
  };

  if (!data || data.length === 0) {
    return (
      <div className="bg-white rounded-lg border shadow-sm p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">{title}</h3>
        <div className="flex items-center justify-center h-48 text-gray-500">
          No data available
        </div>
      </div>
    );
  }

  // Calculate chart dimensions and scaling
  const maxValue = Math.max(...data.map(d => d.value));
  const minValue = Math.min(...data.map(d => d.value));
  const valueRange = maxValue - minValue || 1;
  const width = 600;
  const chartHeight = height - 40; // Leave space for labels
  
  // Generate SVG path for the line chart
  const pathData = data.map((point, index) => {
    const x = (index / (data.length - 1)) * width;
    const y = chartHeight - ((point.value - minValue) / valueRange) * chartHeight;
    return `${index === 0 ? 'M' : 'L'} ${x} ${y}`;
  }).join(' ');

  // Generate area path (for filled area under line)
  const areaData = `${pathData} L ${width} ${chartHeight} L 0 ${chartHeight} Z`;

  const getCurrentValue = () => {
    return data[data.length - 1]?.value || 0;
  };

  const getValueChange = () => {
    if (data.length < 2) return { change: 0, isPositive: true };
    const current = data[data.length - 1].value;
    const previous = data[data.length - 2].value;
    const change = ((current - previous) / previous) * 100;
    return { change: Math.abs(change), isPositive: current >= previous };
  };

  const { change, isPositive } = getValueChange();

  return (
    <div className="bg-white rounded-lg border shadow-sm p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-medium text-gray-900">{title}</h3>
        <div className="text-right">
          <div className="text-2xl font-bold text-gray-900">
            {getCurrentValue().toFixed(1)}{unit}
          </div>
          {data.length > 1 && (
            <div className={`text-sm ${isPositive ? 'text-green-600' : 'text-red-600'}`}>
              {isPositive ? '↗' : '↘'} {change.toFixed(1)}%
            </div>
          )}
        </div>
      </div>
      
      <div className="relative">
        <svg width="100%" height={height} viewBox={`0 0 ${width} ${height}`} className="overflow-visible">
          {/* Grid lines */}
          <defs>
            <pattern id={`grid-${title}`} width="20" height="20" patternUnits="userSpaceOnUse">
              <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#f3f4f6" strokeWidth="0.5"/>
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill={`url(#grid-${title})`} />
          
          {/* Area under the curve */}
          <path
            d={areaData}
            className={colorClasses[color]}
            fillOpacity="0.2"
          />
          
          {/* Main line */}
          <path
            d={pathData}
            fill="none"
            className={colorClasses[color]}
            strokeWidth="2"
          />
          
          {/* Data points */}
          {data.map((point, index) => {
            const x = (index / (data.length - 1)) * width;
            const y = chartHeight - ((point.value - minValue) / valueRange) * chartHeight;
            return (
              <circle
                key={index}
                cx={x}
                cy={y}
                r="3"
                className={colorClasses[color]}
                fillOpacity="1"
              />
            );
          })}
          
          {/* Y-axis labels */}
          <text x="-5" y="15" fontSize="10" fill="#6b7280" textAnchor="end">
            {maxValue.toFixed(0)}{unit}
          </text>
          <text x="-5" y={chartHeight + 5} fontSize="10" fill="#6b7280" textAnchor="end">
            {minValue.toFixed(0)}{unit}
          </text>
        </svg>
        
        {/* Time labels */}
        <div className="flex justify-between mt-2 text-xs text-gray-500">
          <span>
            {data.length > 0 && new Date(data[0].timestamp).toLocaleTimeString()}
          </span>
          <span>Now</span>
        </div>
      </div>
      
      {/* Statistics */}
      <div className="mt-4 grid grid-cols-3 gap-4 text-center border-t pt-4">
        <div>
          <div className="text-sm text-gray-600">Min</div>
          <div className="font-medium">{minValue.toFixed(1)}{unit}</div>
        </div>
        <div>
          <div className="text-sm text-gray-600">Max</div>
          <div className="font-medium">{maxValue.toFixed(1)}{unit}</div>
        </div>
        <div>
          <div className="text-sm text-gray-600">Avg</div>
          <div className="font-medium">
            {(data.reduce((sum, p) => sum + p.value, 0) / data.length).toFixed(1)}{unit}
          </div>
        </div>
      </div>
    </div>
  );
};

export default MetricsChart;