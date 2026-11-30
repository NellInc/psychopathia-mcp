# Review app dependencies

The app uses the official MCP Apps SDK, `@modelcontextprotocol/ext-apps` 2.0.3, and builds with esbuild 0.25.12. Exact dependencies and integrity hashes are in `package-lock.json`.

The SDK's package metadata labels it MIT. Its distributed LICENSE describes a transition to Apache-2.0, with original MIT contributions retained under MIT. The complete distributed licence is preserved in `licenses/modelcontextprotocol-ext-apps.txt`. MCP client/core packages have the same licensing-transition notice. Do not substitute the package metadata for these licence texts.

All other installed dependencies report MIT, except `which` and `isexe`, which report ISC. Their complete licence texts are preserved in `licenses/`. The deterministic build embeds these licence texts in the single HTML artifact, including build-only dependency notices for conservative distribution. Build-only esbuild platform binaries follow esbuild's MIT licence.

The inline identity mark is the repository's `assets/figures/favicon.svg`. This view loads no remote fonts, imagery, scripts, analytics, or network resources.

Run `npm ci` then `npm run build`. `npm run check` rebuilds in memory and rejects any generated HTML drift. The generated artifact is `../psychopathia_mcp/ui/review.html`.
