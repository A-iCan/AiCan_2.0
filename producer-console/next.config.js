/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  env: {
    // Expose variables to the browser when prefaced with NEXT_PUBLIC_.
  }
};

module.exports = nextConfig;
