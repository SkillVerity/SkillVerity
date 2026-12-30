import { existsSync } from "node:fs";
import path from "node:path";
import type { NextConfig } from "next";

// The website and the API share one private settings file in the project root.
const envFile = path.join(import.meta.dirname, "..", ".env");
if (existsSync(envFile)) process.loadEnvFile(envFile);

const securityHeaders = [
  { key: "Content-Security-Policy", value: "frame-ancestors 'none'; base-uri 'self'; object-src 'none'" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(self), geolocation=()" },
];

const config: NextConfig = {
  // The browser tests build into their own folder, so they never disturb the running website.
  distDir: process.env.BUILD_FOLDER || ".next",
  poweredByHeader: false,
  agentRules: false,
  turbopack: { root: import.meta.dirname },
  // A CV can be 5 MB, plus the rest of the form around it.
  // Going back to a tab within half a minute shows it at once. A change made here empties this memory.
  experimental: { staleTimes: { dynamic: 30 }, serverActions: { bodySizeLimit: "6mb" }, agentUpgrade: false },
  // An address from an earlier version.
  redirects: async () => [{ source: "/scores", destination: "/profile", permanent: false }],
  headers: async () => [{ source: "/:path*", headers: securityHeaders }],
};

export default config;
