// Bundle analysis configuration
// This file is used by @next/bundle-analyzer

const withBundleAnalyzer = require("@next/bundle-analyzer")({
  enabled: process.env.ANALYZE === "true",
});

module.exports = withBundleAnalyzer({
  // Your Next.js config will be merged here
  // This is a separate config file for bundle analysis
});
