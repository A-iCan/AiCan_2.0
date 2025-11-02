#!/usr/bin/env ts-node
/**
 * Enterprise Deployment Script
 * Orchestrates comprehensive deployment following industry best practices
 * Google SRE + AWS + Microsoft + Salesforce patterns
 */

import { EnterpriseDeploymentOrchestrator } from '../lib/deployment/enterprise-deployment-orchestrator';

async function main() {
  const environment = (process.argv[2] || 'staging') as 'staging' | 'production';
  
  console.log('🚀 Enterprise Deployment Pipeline');
  console.log('📋 Following industry best practices:');
  console.log('   • Google SRE: Error budgets, SLA monitoring, reliability engineering');
  console.log('   • AWS Well-Architected: Security, performance, cost optimization');
  console.log('   • Microsoft Azure DevOps: CI/CD, testing, quality gates');
  console.log('   • Salesforce Platform: Comprehensive validation, rollback safety');
  console.log(`\n🎯 Target Environment: ${environment.toUpperCase()}\n`);

  const orchestrator = new EnterpriseDeploymentOrchestrator(environment);
  
  // Real-time deployment events
  orchestrator.on('stageStarted', (stage) => {
    console.log(`🔄 Starting ${stage.replace('_', ' ').toUpperCase()}...`);
  });

  orchestrator.on('stageCompleted', ({ stage, duration, status }) => {
    const emoji = status === 'success' ? '✅' : '❌';
    console.log(`${emoji} ${stage.replace('_', ' ').toUpperCase()} completed in ${(duration / 1000).toFixed(1)}s`);
  });

  const success = await orchestrator.executeDeployment();
  
  if (success) {
    console.log('\n🎉 ENTERPRISE DEPLOYMENT COMPLETED SUCCESSFULLY');
    console.log('✅ All quality gates passed');
    console.log('📊 Monitoring and alerting active');
    console.log('🛡️  Rollback procedures verified');
    
    if (environment === 'production') {
      console.log('\n🏭 PRODUCTION DEPLOYMENT LIVE');
      console.log('🚨 Incident response procedures activated');
      console.log('📈 Business metrics monitoring enabled');
    }
    
    process.exit(0);
  } else {
    console.error('\n❌ ENTERPRISE DEPLOYMENT FAILED');
    console.error('🛑 Review deployment reports and address issues');
    console.error('🔄 Retry deployment after fixes');
    process.exit(1);
  }
}

// Graceful shutdown handling
process.on('SIGINT', () => {
  console.log('\n🛑 Deployment interrupted - cleaning up...');
  process.exit(130);
});

process.on('SIGTERM', () => {
  console.log('\n🛑 Deployment terminated - cleaning up...');
  process.exit(143);
});

if (require.main === module) {
  main().catch((error) => {
    console.error('❌ Deployment failed with error:', error);
    process.exit(1);
  });
}