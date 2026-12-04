import { defineConfig } from "@neon/config/v1";

export default defineConfig({
  // Neon Services Configuration for AHMS
  // Project: org-round-bird-19601308 / round-boat-96893952

  // PostgreSQL database configuration
  database: {
    // Primary database
    primary: {
      // Default: uses project settings
    }
  },

  // Preview services for development/testing
  preview: {
    realtime: true,
  },

  // Authentication (Neon Auth - optional for custom auth)
  auth: true,

  // Edge Functions configuration
  functions: {
    hello: { name: "Hello World", source: "./hello.ts" },
    // Add market data sync functions here when needed
    // market-sync: { name: "Market Data Sync", source: "./functions/market-sync.ts" }
  },

  // Branch policy: per-branch tuning
  // Production branch keeps data, feature branches expire
  branch: (branch) => {
    if (branch.isDefault) {
      // Production branch: no overrides, uses project defaults
      return {
        // Scale settings for production
        // compute: { kind: "shared_cores", version: "neon_conn_pool_1" },
      };
    }
    if (!branch.exists) {
      // New feature branches: auto-expire after 7 days
      // Run `neon checkout <name>` to create a new branch with these settings
      return { ttl: "7d" };
    }
    // Existing branch: no changes
    return {};
  },

  // Service configuration for Django application
  services: {
    // PostgreSQL connection string format:
    // postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require
  },
});