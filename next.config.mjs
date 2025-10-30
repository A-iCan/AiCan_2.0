/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  experimental: {
    serverActions: {
      bodySizeLimit: '50mb',
    },
  },
  // Note: App Router API routes body size is controlled server-side
  // For large payloads, consider streaming/chunked uploads
};

export default nextConfig;
