import type { NextConfig } from "next";
const nextConfig: NextConfig = {
  reactStrictMode: true, devIndicators: false,
  env: { NEXT_PUBLIC_TRACE_HOSTED: process.env.VERCEL === "1" ? "1" : "0" },
};
export default nextConfig;
