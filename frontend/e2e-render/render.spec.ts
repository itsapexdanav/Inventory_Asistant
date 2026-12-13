import { test, expect } from '@playwright/test';
import { writeFileSync } from 'node:fs';

test('Render public pages work without tokens or inference', async ({ page, request }) => {
  const started = Date.now();
  const location = process.env.RENDER_BASE_URL ? 'live' : 'local';
  const errors: string[] = [];
  const blocked: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/api/v1/**', route => {
    if (route.request().method() === 'POST') {
      blocked.push(new URL(route.request().url()).pathname);
      return route.abort();
    }
    return route.continue();
  });
  expect((await request.get('/api/v1/health')).status()).toBe(200);
  expect((await request.get('/api/v1/products')).status()).toBe(200);
  await page.goto('/settings');
  await expect(page.getByLabel('Deployment access token')).toHaveCount(0);
  await expect(page.getByText('Groq - Live mode', { exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Groq connection', exact: true })).toBeVisible();
  await page.screenshot({ path: `../docs/screenshots/render-public-${location}-01-settings.png`, fullPage: true });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Inventory overview' })).toBeVisible();
  await expect(page.getByLabel('Loading data')).toHaveCount(0);
  await page.screenshot({ path: `../docs/screenshots/render-public-${location}-02-overview.png`, fullPage: true });
  for (const route of ['/inventory', '/data', '/forecasting', '/restocking', '/alerts', '/agents', '/assistant', '/scenarios', '/reports']) {
    await page.goto(route);
    await expect(page.getByRole('main')).toBeVisible();
    await expect(page.getByLabel('Loading data')).toHaveCount(0);
    await expect(page.getByRole('alert')).toHaveCount(0);
  }
  await page.goto('/settings');
  await page.getByLabel('Theme preference').selectOption('dark');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.getByRole('heading', { name: 'Groq connection', exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: `../docs/screenshots/render-public-${location}-03-mobile.png`, fullPage: true });
  expect(errors).toEqual([]);
  expect(blocked).toEqual([]);
  writeFileSync(`../docs/render_public_${location}_browser_verification.json`, JSON.stringify({ recorded_at_utc: new Date().toISOString(), passed: true, base_url: test.info().project.use.baseURL, public_access_without_token: true, all_eleven_routes: true, groq_inference_requests: 0, page_errors: errors, blocked_posts: blocked, duration_seconds: (Date.now() - started) / 1000 }, null, 2));
});
