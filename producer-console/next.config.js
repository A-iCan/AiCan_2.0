/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  env: {
    // Expose variables to the browser when prefaced with NEXT_PUBLIC_.
  },
  redirects: async () => {
    return [
      {
        source: '/',
        destination: '/dashboard',
        permanent: true,
      },
      {
        source: '/index',
        destination: '/dashboard',
        permanent: true,
      },
    ];
  },
  rewrites: async () => {
    return {
      afterFiles: [
        {
          source: '/:path*',
          destination: '/dashboard',
        },
      ],
    };
  },
};

module.exports = nextConfig;
// Updated: $(date)
