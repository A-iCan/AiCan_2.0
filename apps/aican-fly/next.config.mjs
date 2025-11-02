/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  
  experimental: {
    serverActions: {
      allowedOrigins: ['localhost:3007', 'aican-fly.vercel.app', 'aican-fly-*.vercel.app']
    }
  },
  
  swcMinify: true,
  productionBrowserSourceMaps: false,
  
  env: {
    DUFFEL_ENV: process.env.DUFFEL_ENV || 'live',
    DUFFEL_ACCESS_TOKEN: process.env.DUFFEL_ACCESS_TOKEN,
    JWT_SECRET: process.env.JWT_SECRET,
  },
  
  async headers() {
    return [
      {
        source: '/api/:path*',
        headers: [
          { key: 'Cache-Control', value: 'no-cache, no-store, must-revalidate' },
          { key: 'Pragma', value: 'no-cache' },
          { key: 'Expires', value: '0' },
        ],
      },
    ];
  },
  
  async redirects() {
    return [
      {
        source: '/home',
        destination: '/',
        permanent: true,
      },
    ];
  },
};

export default nextConfig;
