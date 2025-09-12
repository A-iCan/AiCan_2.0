import { AgentResult, Task } from '../core/types.js';

export type PerformanceMetric = {
  name: string;
  value: number;
  unit: string;
  threshold: number;
  passed: boolean;
};

export type PerformanceTest = {
  name: string;
  command: string;
  parser: (output: string) => PerformanceMetric[];
  timeoutMs?: number;
};

export type PerformanceReport = {
  metrics: PerformanceMetric[];
  score: number;
  passed: boolean;
  recommendations: string[];
};

const performanceTests: PerformanceTest[] = [
  {
    name: 'Bundle Size Analysis',
    command: 'du -sh dist/ node_modules/ 2>/dev/null || echo "dist: 0K, node_modules: 0K"',
    parser: (output) => {
      const lines = output.split('\n');
      const metrics: PerformanceMetric[] = [];
      
      lines.forEach(line => {
        if (line.includes('dist/')) {
          const size = parseFloat(line.match(/([0-9.]+)[KMG]?/)?.[1] || '0');
          const unit = line.match(/[0-9.]+([KMG])/)?.[1] || 'K';
          const sizeInMB = unit === 'M' ? size : unit === 'G' ? size * 1000 : size / 1000;
          
          metrics.push({
            name: 'Bundle Size',
            value: sizeInMB,
            unit: 'MB',
            threshold: 10, // 10MB threshold
            passed: sizeInMB < 10
          });
        }
        
        if (line.includes('node_modules/')) {
          const size = parseFloat(line.match(/([0-9.]+)[KMG]?/)?.[1] || '0');
          const unit = line.match(/[0-9.]+([KMG])/)?.[1] || 'K';
          const sizeInMB = unit === 'M' ? size : unit === 'G' ? size * 1000 : size / 1000;
          
          metrics.push({
            name: 'Dependencies Size',
            value: sizeInMB,
            unit: 'MB',
            threshold: 500, // 500MB threshold
            passed: sizeInMB < 500
          });
        }
      });
      
      return metrics;
    },
    timeoutMs: 15000
  },
  {
    name: 'Memory Usage',
    command: 'ps -o pid,vsz,rss,comm -p $$ | tail -1',
    parser: (output) => {
      const parts = output.trim().split(/\s+/);
      const rss = parseInt(parts[2] || '0') / 1024; // Convert KB to MB
      
      return [{
        name: 'Memory Usage',
        value: rss,
        unit: 'MB',
        threshold: 512, // 512MB threshold
        passed: rss < 512
      }];
    },
    timeoutMs: 5000
  },
  {
    name: 'Build Time',
    command: 'time -p npm run build 2>&1 | grep real || echo "real 0.00"',
    parser: (output) => {
      const timeMatch = output.match(/real\s+([0-9.]+)/);
      const buildTime = parseFloat(timeMatch?.[1] || '0');
      
      return [{
        name: 'Build Time',
        value: buildTime,
        unit: 'seconds',
        threshold: 60, // 60 seconds threshold
        passed: buildTime < 60
      }];
    },
    timeoutMs: 120000 // 2 minutes for build
  }
];

async function runPerformanceTest(test: PerformanceTest): Promise<PerformanceMetric[]> {
  const { execa } = await import('execa');
  
  try {
    const cp = execa({ shell: true })`${test.command}`;
    const timeout = setTimeout(() => cp.kill('SIGTERM', { forceKillAfterTimeout: 2000 }), test.timeoutMs ?? 30000);
    const { stdout } = await cp;
    clearTimeout(timeout);
    
    return test.parser(stdout);
    
  } catch (error: any) {
    console.warn(`Performance test ${test.name} failed:`, error.message);
    return [{
      name: test.name,
      value: -1,
      unit: 'error',
      threshold: 0,
      passed: false
    }];
  }
}

export async function PerformanceAgent(task: Task): Promise<AgentResult> {
  const allMetrics: PerformanceMetric[] = [];
  
  for (const test of performanceTests) {
    const metrics = await runPerformanceTest(test);
    allMetrics.push(...metrics);
  }
  
  // Calculate performance score
  const totalMetrics = allMetrics.length;
  const passedMetrics = allMetrics.filter(m => m.passed).length;
  const score = totalMetrics > 0 ? Math.round((passedMetrics / totalMetrics) * 100) : 0;
  
  // Generate recommendations
  const recommendations: string[] = [];
  allMetrics.forEach(metric => {
    if (!metric.passed) {
      switch (metric.name) {
        case 'Bundle Size':
          recommendations.push(`Reduce bundle size from ${metric.value}${metric.unit} to under ${metric.threshold}${metric.unit} using code splitting and tree shaking`);
          break;
        case 'Dependencies Size':
          recommendations.push(`Optimize dependencies size from ${metric.value}${metric.unit} to under ${metric.threshold}${metric.unit} by removing unused packages`);
          break;
        case 'Memory Usage':
          recommendations.push(`Reduce memory usage from ${metric.value}${metric.unit} to under ${metric.threshold}${metric.unit} by optimizing memory allocation`);
          break;
        case 'Build Time':
          recommendations.push(`Improve build time from ${metric.value} ${metric.unit} to under ${metric.threshold} ${metric.unit} using incremental builds or caching`);
          break;
        default:
          recommendations.push(`Optimize ${metric.name}: current ${metric.value}${metric.unit}, target: under ${metric.threshold}${metric.unit}`);
      }
    }
  });
  
  const report: PerformanceReport = {
    metrics: allMetrics,
    score,
    passed: score >= 75, // 75% threshold for performance
    recommendations
  };
  
  // Generate performance report files
  const fs = await import('node:fs');
  fs.writeFileSync('performance-report.json', JSON.stringify(report, null, 2));
  
  // Generate performance summary
  const summary = {
    timestamp: new Date().toISOString(),
    score,
    status: report.passed ? 'OPTIMAL' : 'NEEDS_OPTIMIZATION',
    metrics_passed: passedMetrics,
    metrics_total: totalMetrics,
    recommendations: recommendations.slice(0, 3) // Top 3 recommendations
  };
  
  fs.writeFileSync('performance-summary.json', JSON.stringify(summary, null, 2));
  
  return {
    ok: report.passed,
    data: report
  };
}