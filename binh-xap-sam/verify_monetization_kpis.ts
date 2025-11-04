/**
 * Verify Monetization KPIs Implementation
 * CG Directive: cg-monetize-20251102-01
 * Verifies: checkout_start_rate, checkout_success_rate, ARPPU
 */

import { calculateKPIs } from '../lib/kpi-calculator';

async function verify() {
  console.log('🔬 Verifying Monetization KPIs Implementation...\n');

  // Test KPI calculator
  const kpis = await calculateKPIs();

  console.log('✅ KPI Calculator Operational');
  console.log(`   Funnel: ${JSON.stringify(kpis.funnel)}`);
  console.log(`   Rates: ${JSON.stringify(kpis.rates)}`);
  console.log(`   Revenue: ${JSON.stringify(kpis.revenue)}`);

  // Verify all required metrics exist
  const requiredMetrics = ['checkout_start_rate', 'checkout_success_rate'];
  const requiredRevenueMetrics = ['ARPPU'];

  let allPresent = true;

  for (const metric of requiredMetrics) {
    if (!kpis.rates[metric]) {
      console.error(`❌ Missing metric: ${metric}`);
      allPresent = false;
    } else {
      console.log(`✅ ${metric}: ${kpis.rates[metric]}`);
    }
  }

  for (const metric of requiredRevenueMetrics) {
    if (kpis.revenue[metric] === undefined) {
      console.error(`❌ Missing revenue metric: ${metric}`);
      allPresent = false;
    } else {
      console.log(`✅ ${metric}: ${kpis.revenue[metric]}`);
    }
  }

  if (allPresent) {
    console.log('\n✅ ALL KPIs VERIFIED - Implementation Complete');
    return true;
  } else {
    console.log('\n❌ VERIFICATION FAILED - Missing KPIs');
    return false;
  }
}

verify().catch(console.error);
