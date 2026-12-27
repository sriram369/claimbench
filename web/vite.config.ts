import { execSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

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

// The places for v2's numbers are all empty or all filled (scripts/build_site_data.py --v2). A build
// with only some of them stops here, so no missing number can go live.
function v2Places(): Plugin {
  const file = path.resolve(__dirname, "src/data/v2.json");
  return {
    name: "v2-places",
    buildStart() {
      const { published, ...places } = JSON.parse(readFileSync(file, "utf8")) as Record<string, unknown>;
      const empty: string[] = [];
      const filled: string[] = [];
      const look = (value: unknown, name: string) => {
        if (value === null || value === "" || (Array.isArray(value) && value.length === 0)) empty.push(name);
        else if (typeof value === "object") for (const [k, v] of Object.entries(value)) look(v, `${name}.${k}`);
        else filled.push(name);
      };
      for (const [name, value] of Object.entries(places)) look(value, name);
      if (published && empty.length) this.error(`v2 results are marked as published, but these are empty: ${empty.join(", ")}`);
      if (!published && filled.length) this.error(`v2 results are not published, but these are filled: ${filled.join(", ")}`);
    },
  };
}

export default defineConfig({
  plugins: [react(), v2Places()],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
  define: { __BUILD_COMMIT__: JSON.stringify(commit()) },
});
