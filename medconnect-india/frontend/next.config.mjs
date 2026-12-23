/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  experimental: { cpus: 1 },
  productionBrowserSourceMaps: false,
  distDir: process.env.NEXT_DIST_DIR || '.next',
  reactStrictMode: true,
  poweredByHeader: false,
  eslint: {
    ignoreDuringBuilds: true,
  },
  async rewrites() {
    // Browser requests stay on the frontend origin.  This is essential when a
    // developer opens the app through a LAN address: 127.0.0.1 would otherwise
    // mean the visitor's computer, not the machine hosting the API.
    const dev = process.env.NODE_ENV === "development";
    const backend = process.env.API_INTERNAL_URL || (dev ? "http://127.0.0.1:8000" : "http://backend:8000");
    const origin = new URL(backend);
    if (origin.username || origin.password || origin.pathname !== "/" || origin.search || origin.hash ||
        (!dev && origin.origin !== "http://backend:8000") ||
        !["http:", "https:"].includes(origin.protocol)) {
      throw new Error("Unapproved API origin for this build");
    }
    return [{ source: "/api/v1/:path*", destination: `${origin.origin}/api/v1/:path*` }];
  },
  async headers() {
    return [
      {
        source: '/(.*)',
        headers: [
          {
            key: 'Content-Security-Policy',
            value: `default-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'self'; script-src 'self' ${process.env.NODE_ENV === 'development' ? "'unsafe-eval' " : ""}'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; frame-src 'self' blob:; worker-src 'self'; manifest-src 'self'; connect-src 'self'; object-src 'none';`,
          },
          {
            key: 'X-Content-Type-Options',
            value: 'nosniff',
          },
          {
            key: 'X-Frame-Options',
            value: 'SAMEORIGIN',
          },
          {
            key: 'X-XSS-Protection',
            value: '1; mode=block',
          },
          {
            key: 'Referrer-Policy',
            value: 'strict-origin-when-cross-origin',
          },
          {
            key: 'Permissions-Policy',
            value: 'camera=(), microphone=(), geolocation=()',
          },
        ],
      },
    ];
  },
};

export default nextConfig;
