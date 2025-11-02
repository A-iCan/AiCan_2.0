/**
 * AiCan Fly - Enterprise Next.js Configuration
 * Following Google/AWS/Microsoft best practices for production deployments
 */

/** @type {import('next').NextConfig} */
const nextConfig = {
  // Enterprise Performance Optimizations (Google best practices)
  experimental: {
    appDir: true,
    serverComponentsExternalPackages: [],
    optimizeCss: true,
    esmExternals: true,
  },

  // AWS CloudFront & CDN Optimization
  images: {
    domains: ['localhost'],
    unoptimized: false,
    remotePatterns: [
      {
        protocol: 'https',
        hostname: '**',
      },
    ],
  },

  // Microsoft Azure-style Environment Configuration
  env: {
    FLY_PORT: process.env.FLY_PORT || '3007',
    DUFFEL_API_KEY: process.env.DUFFEL_API_KEY,
    DUFFEL_ENV: process.env.DUFFEL_ENV || 'test',
    DUFFEL_CURRENCY: process.env.DUFFEL_CURRENCY || 'USD',
    S2_PROJECT: process.env.S2_PROJECT || 'aican',
    S2_GROUP: process.env.S2_GROUP || 'fly',
    S2_ROLE: process.env.S2_ROLE || 'web',
  },

  // Salesforce-level Security Headers
  async headers() {
    return [
      {
        source: '/(.*)',
        headers: [
          {
            key: 'X-Frame-Options',
            value: 'DENY',
          },
          {
            key: 'X-Content-Type-Options',
            value: 'nosniff',
          },
          {
            key: 'X-XSS-Protection',
            value: '1; mode=block',
          },
          {
            key: 'Strict-Transport-Security',
            value: 'max-age=31536000; includeSubDomains',
          },
          {
            key: 'Content-Security-Policy',
            value: "default-src 'self'; script-src 'self' 'unsafe-eval' 'unsafe-inline'; style-src 'self' 'unsafe-inline';",
          },
        ],
      },
    ];
  },

  // Enterprise Build Optimizations
  webpack: (config, { buildId, dev, isServer, defaultLoaders, webpack }) => {
    // Google-style bundle optimization
    config.optimization = {
      ...config.optimization,
      splitChunks: {
        chunks: 'all',
        cacheGroups: {
          default: {
            minChunks: 2,
            priority: -20,
            reuseExistingChunk: true,
          },
          vendor: {
            test: /[\\/]node_modules[\\/]/,
            name: 'vendors',
            priority: -10,
            chunks: 'all',
          },
        },
      },
    };

    return config;
  },

  // Microsoft-style Development Experience
  typescript: {
    ignoreBuildErrors: false,
  },

  // AWS Well-Architected Framework - Performance
  compress: true,
  poweredByHeader: false,
  generateEtags: true,

  // Enterprise Monitoring (Salesforce patterns)
  onDemandEntries: {
    maxInactiveAge: 25 * 1000,
    pagesBufferLength: 2,
  },
};

module.exports = nextConfig;