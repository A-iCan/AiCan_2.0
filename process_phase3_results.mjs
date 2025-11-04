
import fs from 'fs';

const INPUT_FILE = './2025-10-28_phase3_measurements.json';

// Function to calculate the 95% confidence interval for a binomial proportion
function calculateConfidenceInterval(successRate, total) {
  if (total === 0) {
    return { lower: 0, upper: 0 };
  }

  const successes = Math.round(successRate * total);
  const z = 1.96; // Z-score for 95% confidence
  const margin = z * Math.sqrt((successRate * (1 - successRate)) / total);

  return {
    lower: Math.max(0, successRate - margin),
    upper: Math.min(1, successRate + margin)
  };
}

const phase3Data = JSON.parse(fs.readFileSync(INPUT_FILE, 'utf-8'));
const { metrics, total_requests } = phase3Data;

const successRate = metrics.verification_success_rate.value;
const confidenceInterval = calculateConfidenceInterval(successRate, total_requests);

const outputData = {
  ...phase3Data,
  confidenceInterval: {
    level: '95%',
    metric: 'verification_success_rate',
    ...confidenceInterval
  }
};

fs.writeFileSync('phase3-statistical-validation.json', JSON.stringify(outputData, null, 2));

console.log('Phase 3 results processed and saved to phase3-statistical-validation.json');
console.log(`95% Confidence Interval for verification success rate: [${confidenceInterval.lower.toFixed(4)}, ${confidenceInterval.upper.toFixed(4)}]`);
