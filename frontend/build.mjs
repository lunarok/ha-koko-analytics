// Bundles the card (with Lit) into the integration, where Home Assistant serves it.
import { build } from "esbuild";

await build({
  entryPoints: ["src/koko-analytics-card.ts"],
  outfile: "../custom_components/koko_analytics/dist/koko-analytics-card.js",
  bundle: true,
  format: "esm",
  target: "es2022",
  minify: true,
  legalComments: "none",
  logLevel: "info",
});
