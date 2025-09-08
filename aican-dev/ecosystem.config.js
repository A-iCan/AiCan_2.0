module.exports = {
  apps: [
    {
      name: 'aican-fly-ai-gateway',
      script: 'services/ai-gateway/index.js',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env: {
        NODE_ENV: 'development',
        PORT: 3003
      }
    },
    {
      name: 'aican-fly-search',
      script: 'services/search/index.js',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env: {
        NODE_ENV: 'development',
        PORT: 3004
      }
    },
    {
      name: 'aican-fly-booking',
      script: 'services/booking/index.js',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env: {
        NODE_ENV: 'development',
        PORT: 3005
      }
    }
  ]
};
