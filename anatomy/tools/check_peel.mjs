// Does "Uncover" really bring every muscle no tap reaches into view? Needs the preview server:
//   npm run build && npx vite preview --config web/vite.config.ts --port 4173 &
//   node tools/check_peel.mjs        adds the share left uncovered to data/rig/tap-census.csv
import { readFileSync, writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const rows = readFileSync("data/rig/tap-census.csv", "utf8").trim().split("\n");
const atlas = JSON.parse(readFileSync("web/public/data/atlas/atlas.json", "utf8"));
const file = new Map(atlas.shapes.map((s) => [`"${s.name}"`, s.file]));
const browser = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] });
const page = await browser.newPage({ viewport: { width: 360, height: 740 } });
await page.goto("http://localhost:4173/?hold-muscles");
await page.waitForFunction(() => window.atlasDebug?.ready(), null, { timeout: 120_000 });
const out = [rows[0].replace(/,clear_after_uncover$/, "") + ",clear_after_uncover"];
const poor = [];
for (const row of rows.slice(1)) {
  const cells = row.split(",").slice(0, 9);
  let clear = "";
  if (cells[4] === "no") {
    clear = Math.round(100 * await page.evaluate((id) => window.atlasDebug.uncovered(id), file.get(cells[0])));
    if (clear < 90) poor.push(`${cells[0]} ${clear}%`);
  }
  out.push([...cells, clear].join(","));
}
writeFileSync("data/rig/tap-census.csv", out.join("\n") + "\n");
console.log(`${poor.length} muscles stay partly covered:`, poor);
await browser.close();
