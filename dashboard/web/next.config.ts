import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // DuckDB ships a native binding; load it from node_modules instead of bundling.
  serverExternalPackages: ["@duckdb/node-api", "@duckdb/node-bindings"],
};

export default nextConfig;
