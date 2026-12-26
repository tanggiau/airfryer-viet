/** @type {import('next').NextConfig} */
const backendInternal = process.env.BACKEND_INTERNAL_URL || "http://127.0.0.1:8000";

const nextConfig = {
  reactStrictMode: true,
  images: {
    unoptimized: true,
  },
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${backendInternal}/api/v1/:path*`,
      },
      {
        source: "/media/:path*",
        destination: `${backendInternal}/media/:path*`,
      },
    ];
  },
};

export default nextConfig;
