// Infrastructure as Code - AWS CDK pattern for Vercel/Edge deployment
import { VercelInfrastructure } from './stacks/vercel-stack';
import { MonitoringStack } from './stacks/monitoring-stack';
import { SecurityStack } from './stacks/security-stack';

interface Environment {
  account: string;
  region: string;
  stage: 'dev' | 'staging' | 'prod';
}

interface AiCanFlyConfig {
  appName: string;
  domains: {
    production: string;
    staging: string;
  };
  monitoring: {
    alertEmail: string;
    slackWebhook?: string;
  };
  security: {
    allowedOrigins: string[];
    rateLimits: {
      requests: number;
      window: string;
    };
  };
}

class AiCanFlyInfrastructure {
  private config: AiCanFlyConfig;
  private environment: Environment;

  constructor(config: AiCanFlyConfig, environment: Environment) {
    this.config = config;
    this.environment = environment;
  }

  deploy() {
    console.log(`🚀 Deploying AiCan Fly infrastructure to ${this.environment.stage}`);
    
    // 1. Core Application Stack (Vercel)
    const appStack = new VercelInfrastructure(this, {
      appName: this.config.appName,
      stage: this.environment.stage,
      domain: this.getDomain(),
      envVars: this.getEnvironmentVariables(),
    });

    // 2. Monitoring & Observability
    const monitoring = new MonitoringStack(this, {
      appName: this.config.appName,
      stage: this.environment.stage,
      alertEmail: this.config.monitoring.alertEmail,
      slackWebhook: this.config.monitoring.slackWebhook,
      dashboards: [
        'golden-signals',
        'business-metrics',
        'error-tracking'
      ]
    });

    // 3. Security & Compliance
    const security = new SecurityStack(this, {
      appName: this.config.appName,
      stage: this.environment.stage,
      allowedOrigins: this.config.security.allowedOrigins,
      rateLimits: this.config.security.rateLimits,
    });

    return {
      app: appStack,
      monitoring,
      security,
    };
  }

  private getDomain(): string {
    return this.environment.stage === 'prod' 
      ? this.config.domains.production
      : this.config.domains.staging;
  }

  private getEnvironmentVariables(): Record<string, string> {
    const baseVars = {
      NODE_ENV: this.environment.stage === 'prod' ? 'production' : 'development',
      STAGE: this.environment.stage,
      REGION: this.environment.region,
    };

    const stageSpecificVars = {
      dev: {
        LOG_LEVEL: 'debug',
        ENABLE_DEBUG: 'true',
      },
      staging: {
        LOG_LEVEL: 'info',
        ENABLE_DEBUG: 'false',
      },
      prod: {
        LOG_LEVEL: 'warn',
        ENABLE_DEBUG: 'false',
      },
    };

    return {
      ...baseVars,
      ...stageSpecificVars[this.environment.stage],
    };
  }
}

// Configuration for different environments
const environments: Record<string, Environment> = {
  dev: {
    account: process.env.AWS_ACCOUNT_ID || '',
    region: 'us-west-2',
    stage: 'dev',
  },
  staging: {
    account: process.env.AWS_ACCOUNT_ID || '',
    region: 'us-west-2', 
    stage: 'staging',
  },
  prod: {
    account: process.env.AWS_PROD_ACCOUNT_ID || process.env.AWS_ACCOUNT_ID || '',
    region: 'us-east-1', // For global edge distribution
    stage: 'prod',
  },
};

const config: AiCanFlyConfig = {
  appName: 'aican-fly',
  domains: {
    production: 'fly.aican.app',
    staging: 'staging-fly.aican.app',
  },
  monitoring: {
    alertEmail: process.env.ALERT_EMAIL || 'alerts@aican.app',
    slackWebhook: process.env.SLACK_WEBHOOK,
  },
  security: {
    allowedOrigins: [
      'https://fly.aican.app',
      'https://staging-fly.aican.app',
      'https://localhost:3000',
    ],
    rateLimits: {
      requests: 100,
      window: '15m',
    },
  },
};

// Deploy based on STAGE environment variable
const stage = process.env.STAGE as keyof typeof environments || 'dev';
const environment = environments[stage];

if (!environment) {
  throw new Error(`Unknown stage: ${stage}. Valid stages: ${Object.keys(environments).join(', ')}`);
}

// Main deployment
const infrastructure = new AiCanFlyInfrastructure(config, environment);
const stacks = infrastructure.deploy();

console.log(`✅ Infrastructure deployment completed for ${stage}`);
console.log(`🌐 Application URL: https://${config.domains[stage === 'prod' ? 'production' : 'staging']}`);

export { AiCanFlyInfrastructure, type AiCanFlyConfig, type Environment };