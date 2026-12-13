import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './e2e-render', workers: 1, timeout: 180000,
  expect: { timeout: 30000 },
  use: { baseURL: process.env.RENDER_BASE_URL ?? 'http://127.0.0.1:5180', headless: true, viewport: { width: 1440, height: 1000 }, trace: 'off' },
});
