const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  skipTrailingSlashRedirect: true,
  // Phase 3.4: Re-enable ESLint and TypeScript checks in production builds.
  // In development (next dev), these still run but don't block the dev server.
  // In CI/production builds, errors will now fail the build.
  eslint: {
    ignoreDuringBuilds: false,
  },
  typescript: {
    ignoreBuildErrors: false,
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Cache-Control", value: "no-store, no-cache, must-revalidate, proxy-revalidate" },
          { key: "Pragma", value: "no-cache" },
          { key: "Expires", value: "0" },
          // CSP — enforced mode (switched from Report-Only after verification)
          // Google Identity Services (@react-oauth/google) loads from accounts.google.com
          // and renders its button in an iframe — script-src, frame-src, and connect-src
          // must all allow Google's domains or the Sign-In button silently fails.
          { key: "Content-Security-Policy", value: "default-src 'self'; script-src 'self' 'unsafe-eval' 'unsafe-inline' https://accounts.google.com https://static.cloudflareinsights.com; style-src 'self' 'unsafe-inline' https://accounts.google.com; connect-src 'self' https://*.kru-platform.com wss://*.kru-platform.com https://accounts.google.com https://oauth2.googleapis.com https://cloudflareinsights.com; img-src 'self' data: https: blob:; font-src 'self' data:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-src https://accounts.google.com; frame-ancestors 'none'; report-uri /api/v1/csp-report" },
        ],
      },
    ];
  },
  async rewrites() {
    const backendUrl = process.env.BACKEND_URL || "http://localhost:8000";
    return [
      {
        source: "/api/:path*",
        destination: `${backendUrl}/api/:path*`,
      },
    ];
  },
  experimental: {
    optimizePackageImports: ["lucide-react"],
    // Timetable generation can run a CP-SAT solve for >30s — the default
    // rewrite proxy timeout (~30s) would 500 long /api calls before the
    // backend answers.
    proxyTimeout: 300000,
  },
  images: {
    domains: ["localhost"],
    remotePatterns: [
      {
        protocol: "https",
        hostname: "**",
      },
    ],
    formats: ["image/avif", "image/webp"],
    deviceSizes: [640, 750, 828, 1080, 1200, 1920, 2048, 3840],
    imageSizes: [16, 32, 48, 64, 96, 128, 256, 384],
  },
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL ?? "",
    NEXT_PUBLIC_WS_URL: process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000",
  },
  webpack: (config) => {
    config.resolve.fallback = { ...config.resolve.fallback, fs: false };
    
    // Performance budget configuration
    config.performance = {
      maxEntrypointSize: 244000, // 244KB
      maxAssetSize: 244000, // 244KB
      hints: process.env.NODE_ENV === "production" ? "warning" : false,
    };
    
    if (process.env.ANALYZE === "true") {
      const { BundleAnalyzerPlugin } = require("webpack-bundle-analyzer");
      config.plugins.push(
        new BundleAnalyzerPlugin({
          analyzerMode: "server",
          analyzerPort: 8888,
          openAnalyzer: true,
        })
      );
    }
    return config;
  },
  // Enable compression
  compress: true,
  // Production source maps
  productionBrowserSourceMaps: false,
  allowedDevOrigins: ["*.trycloudflare.com", "*.cloudflareaccess.com"],
};

module.exports = nextConfig;
