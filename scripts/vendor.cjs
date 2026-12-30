// Keep the browser assets available without Node.js at runtime.
const { mkdirSync, copyFileSync, readFileSync, writeFileSync } = require("node:fs");
const target = "frontend/vendor/";
mkdirSync(target, { recursive: true });
const font = "node_modules/@fontsource-variable/inter/";
copyFileSync(font + "files/inter-latin-wght-normal.woff2", target + "inter.woff2");
copyFileSync(font + "LICENSE", target + "inter-LICENSE.txt");
copyFileSync("node_modules/chart.js/LICENSE.md", target + "chart-LICENSE.md");
const chart = readFileSync("node_modules/chart.js/dist/chart.umd.js", "utf8");
writeFileSync(target + "chart.umd.js", chart.replace(/\/\/# sourceMappingURL=.*/, "").trimEnd() + "\n");
