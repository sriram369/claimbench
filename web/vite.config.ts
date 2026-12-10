import { execSync } from "node:child_process";
import path from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Stamp the commit the site is built from: BUILD_COMMIT on CLI deploys, Vercel's git integration
// otherwise, else git itself. Never guessed: an unknown commit stays "unknown".
function commit(): string {
  const fromEnv = process.env.BUILD_COMMIT || process.env.VERCEL_GIT_COMMIT_SHA;
  if (fromEnv) return fromEnv;
  try {
    return execSync("git rev-parse HEAD", { stdio: ["ignore", "pipe", "ignore"] }).toString().trim();
  } catch {
    return "unknown";
  }
}

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
  define: { __BUILD_COMMIT__: JSON.stringify(commit()) },
});
