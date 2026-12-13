import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './e2e-docker',
  workers: 1,
  timeout: 600000,
  expect: { timeout: 20000 },
  use: {
    baseURL: process.env.DOCKER_FRONTEND_URL ?? 'http://127.0.0.1:5175',
    headless: true,
    viewport: { width: 1440, height: 1000 },
    trace: 'retain-on-failure',
  },
});
