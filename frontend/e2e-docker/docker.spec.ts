import { test, expect } from '@playwright/test';
import { writeFileSync } from 'node:fs';

test('Docker UI preserves workflows and displays genuine live Qwen', async ({ page, request }) => {
  test.skip(process.env.DOCKER_LIVE_TESTS !== '1', 'Live inference is opt-in; preserves free-tier quota.');
  const started = Date.now();
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const config = await (await request.get('/api/v1/config')).json();
  expect(config.agent_mode).toBe('live');
  test.skip(config.llm_provider !== 'ollama', 'Historical full Qwen journey; use capped Groq smoke instead.');
  expect(config.langsmith_tracing).toBe(true);
  const suffix = Date.now().toString();
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Inventory overview' })).toBeVisible();
  await expect(page.getByLabel('Loading data')).toHaveCount(0);
  await expect(page.getByText('Local Qwen - Live mode', { exact: true })).toBeVisible();
  await page.screenshot({ path: '../docs/screenshots/docker-01-overview-light.png', fullPage: true });

  await page.goto('/inventory');
  await page.getByRole('button', { name: 'Add product', exact: true }).click();
  await page.getByLabel('SKU', { exact: true }).fill(`DOCKER-UI-${suffix}`);
  await page.getByRole('textbox', { name: 'Product name', exact: true }).fill(`Docker browser product ${suffix}`);
  await page.getByRole('spinbutton', { name: 'Current stock', exact: true }).fill('25');
  await page.getByRole('spinbutton', { name: 'Unit cost (INR)', exact: true }).fill('100.25');
  await page.getByRole('spinbutton', { name: 'Selling price (INR)', exact: true }).fill('150.50');
  await page.getByRole('button', { name: 'Save product', exact: true }).click();
  await expect(page.getByRole('dialog')).toBeHidden();
  await page.getByLabel('Search products').fill(`DOCKER-UI-${suffix}`);
  await expect(page.getByText(`Docker browser product ${suffix}`, { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByText(`Docker browser product ${suffix}`, { exact: true })).toBeVisible();

  await page.goto('/data');
  await page.getByRole('combobox', { name: /^Dataset type/ }).selectOption('inventory');
  const csv = `sku,name,category_id,supplier_id,current_stock,minimum_stock,safety_stock,unit_cost,selling_price,supplier_lead_time_days\nDOCKER-UI-CSV-${suffix},Docker browser CSV ${suffix},1,1,10,5,3,100,150,4\n`;
  await page.getByLabel('Upload CSV').setInputFiles({ name: 'docker-ui.csv', mimeType: 'text/csv', buffer: Buffer.from(csv) });
  await expect(page.getByText('Ready for review', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Confirm import of 1 rows' }).click();
  await expect(page.getByText('confirmed', { exact: true }).first()).toBeVisible();

  await page.goto('/forecasting');
  await page.getByRole('combobox', { name: /^Product/ }).selectOption({ label: 'Wireless Mouse' });
  await page.getByRole('combobox', { name: /^Horizon/ }).selectOption('7');
  await page.getByRole('button', { name: 'Generate forecast' }).click();
  await expect(page.getByRole('heading', { name: 'Model comparison', exact: true })).toBeVisible({ timeout: 60000 });
  await page.screenshot({ path: '../docs/screenshots/docker-02-forecast.png', fullPage: true });

  await page.goto('/restocking');
  await page.getByRole('combobox', { name: /^Product/ }).selectOption({ label: 'Wireless Mouse' });
  await page.getByRole('combobox', { name: /^Review period/ }).selectOption('7');
  await page.getByRole('button', { name: 'Calculate recommendation' }).click();
  await expect(page.getByRole('dialog')).toBeVisible({ timeout: 60000 });
  await page.getByRole('button', { name: 'Confirm approval' }).click();
  await expect(page.getByRole('dialog')).toBeHidden();
  await expect(page.getByText('approved', { exact: true }).first()).toBeVisible();

  await page.goto('/scenarios');
  await page.getByRole('combobox', { name: /^Product/ }).selectOption({ label: 'Wireless Mouse' });
  await page.getByRole('button', { name: 'Run simulation' }).click();
  await expect(page.getByRole('heading', { name: 'Baseline vs. adjusted' })).toBeVisible({ timeout: 60000 });

  await page.goto('/agents');
  await page.getByLabel('Inventory objective').fill('Show low-stock products');
  const workflowStarted = Date.now();
  await page.getByRole('button', { name: 'Run workflow' }).click();
  await expect(page).toHaveURL(/run=/);
  const runId = new URL(page.url()).searchParams.get('run')!;
  await expect(page.getByText('live', { exact: true })).toBeVisible();
  await expect(page.getByText('Workflow finished; human review is required for pending drafts.')).toBeVisible({ timeout: 300000 });
  const run = await (await request.get(`/api/v1/agents/runs/${runId}`)).json();
  const events = await (await request.get(`/api/v1/agents/runs/${runId}/events`)).json();
  expect(run.mode).toBe('live');
  expect(run.status).toBe('completed');
  expect(run.state.completed_agents).toEqual(expect.arrayContaining(['inventory', 'insights']));
  expect(events.some((event: {event_type: string}) => event.event_type === 'fallback')).toBe(false);
  expect(events.some((event: {event_type: string}) => event.event_type === 'tool_completed')).toBe(true);
  const workflowSeconds = (Date.now() - workflowStarted) / 1000;
  await page.screenshot({ path: '../docs/screenshots/docker-03-live-agents.png', fullPage: true });

  for (const route of ['/assistant', '/alerts', '/reports', '/settings']) {
    await page.goto(route);
    await expect(page.getByRole('main')).toBeVisible();
    await expect(page.getByRole('alert')).toHaveCount(0);
  }
  await page.getByLabel('Theme preference').selectOption('dark');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.screenshot({ path: '../docs/screenshots/docker-04-settings-dark.png', fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Inventory overview' })).toBeVisible();
  await expect(page.getByLabel('Loading data')).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: '../docs/screenshots/docker-05-mobile-dark.png', fullPage: true });
  expect((await request.get('/api/v1/reports/inventory/csv')).status()).toBe(200);
  expect(errors).toEqual([]);
  writeFileSync('../docs/docker_browser_verification.json', JSON.stringify({ recorded_at_utc: new Date().toISOString(), base_url: test.info().project.use.baseURL, passed: true, run_id: runId, mode: run.mode, execution_path: run.state.completed_agents, workflow_seconds: workflowSeconds, total_seconds: (Date.now() - started) / 1000, page_errors: errors, verified: ['same-origin nginx API proxy', 'inventory creation and persistence', 'CSV preview and confirmation', 'forecasting UI', 'human approval UI', 'what-if simulation', 'actual live Qwen workflow and tools', 'all eleven routes', 'dark theme persistence', 'mobile layout', 'CSV export'] }, null, 2));
});
