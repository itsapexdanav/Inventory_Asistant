import { test, expect } from '@playwright/test';
import { readFileSync, writeFileSync } from 'node:fs';

test('Groq runtime status and persisted live result without new inference', async ({ page, request }) => {
  const evidence = JSON.parse(readFileSync('../docs/groq_smoke_verification.json', 'utf8'));
  expect(evidence.live_llm_verified).toBe(true);
  const posts: string[] = [];
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/api/v1/**', route => {
    if (route.request().method() === 'POST') {
      posts.push(route.request().url());
      return route.abort();
    }
    return route.continue();
  });
  const config = await (await request.get('/api/v1/config')).json();
  expect(config.llm_provider).toBe('groq');
  expect(config.agent_mode).toBe('live');
  expect(config.llm_configured).toBe(true);
  await page.goto('/settings');
  await expect(page.getByText('Groq - Live mode', { exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Groq connection', exact: true })).toBeVisible();
  await expect(page.getByText(/openai\/gpt-oss-20b.*API key configured/)).toBeVisible();
  await expect(page.getByText(/Test connection uses one API request/)).toBeVisible();
  await page.screenshot({ path: '../docs/screenshots/groq-01-settings.png', fullPage: true });
  const rid = evidence.runs[0].run_id;
  await page.goto(`/agents?run=${rid}`);
  await expect(page.getByText('live', { exact: true })).toBeVisible();
  await expect(page.getByText(/groq \/ openai\/gpt-oss-20b/)).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Grounded result' })).toBeVisible();
  await expect(page.getByText('tool completed', { exact: true }).first()).toBeVisible();
  await page.screenshot({ path: '../docs/screenshots/groq-02-live-result.png', fullPage: true });
  await page.goto('/settings');
  await page.getByLabel('Theme preference').selectOption('dark');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.getByRole('heading', { name: 'Groq connection', exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: '../docs/screenshots/groq-03-mobile-dark.png', fullPage: true });
  expect(posts).toEqual([]);
  expect(errors).toEqual([]);
  writeFileSync('../docs/groq_browser_verification.json', JSON.stringify({ recorded_at_utc: new Date().toISOString(), passed: true, run_id: rid, provider: config.llm_provider, model: config.llm_model, mode: config.agent_mode, additional_inference_calls: 0, unexpected_posts: posts, page_errors: errors, theme_and_mobile_checked: true }, null, 2));
});
