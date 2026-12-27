import { execFileSync } from "node:child_process";
import { defineConfig } from "@playwright/test";

// A free port for this run, so that two checkouts can test at once. The workers
// load this file again and inherit the port from the environment.
process.env.ATLAS_TEST_PORT ||= execFileSync(process.execPath, ["-e",
  "const s = require('net').createServer().listen(0, '127.0.0.1', () => { console.log(s.address().port); s.close(); });",
]).toString().trim();
const port = process.env.ATLAS_TEST_PORT;

const phone = { hasTouch: true, isMobile: true, deviceScaleFactor: 2 };

export default defineConfig({
  testDir: "web/e2e",
  timeout: 120_000,
  workers: 2,
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    // Software GL, so the checks never touch the GPU.
    launchOptions: { args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] },
  },
  projects: [
    { name: "phone-360", use: { ...phone, viewport: { width: 360, height: 740 } } },
    { name: "phone-340", use: { ...phone, viewport: { width: 340, height: 800 } } },
    { name: "desktop", use: { viewport: { width: 1280, height: 800 } } },
  ],
  webServer: {
    command: `npx vite preview --config web/vite.config.ts --port ${port} --strictPort`,
    url: `http://127.0.0.1:${port}`,
    reuseExistingServer: false,
  },
});
