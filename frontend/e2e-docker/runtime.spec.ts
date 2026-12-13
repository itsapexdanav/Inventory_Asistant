import { test, expect } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

test('capture actual Docker container status and resource output', async ({ page }) => {
  const root = resolve('..');
  const ps = execFileSync('docker', ['compose', 'ps', '--format', 'json'], { cwd: root, encoding: 'utf8' });
  const containers = ps.trim().split('\n').map(line => JSON.parse(line));
  expect(containers).toHaveLength(2);
  expect(containers.every(container => container.Health === 'healthy')).toBe(true);
  const stats = execFileSync('docker', ['stats', '--no-stream', '--format', '{{json .}}', ...containers.map(container => container.Name)], { cwd: root, encoding: 'utf8' });
  const resources = stats.trim().split('\n').map(line => JSON.parse(line));
  const evidence = JSON.parse(readFileSync('../docs/docker_runtime_verification.json', 'utf8'));
  evidence.final_container_status = containers;
  evidence.resource_sample = resources;
  evidence.resource_sample_recorded_at_utc = new Date().toISOString();
  evidence.resource_scope = 'Linux application containers only; native Windows Ollama/GPU memory is separate.';
  writeFileSync('../docs/docker_runtime_verification.json', JSON.stringify(evidence, null, 2));
  const statusTable = execFileSync('docker', ['compose', 'ps', '--format', 'table {{.Name}}\t{{.Status}}\t{{.Ports}}'], { cwd: root, encoding: 'utf8' });
  const resourceTable = execFileSync('docker', ['stats', '--no-stream', '--format', 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.PIDs}}', ...containers.map(container => container.Name)], { cwd: root, encoding: 'utf8' });
  const text = `Actual Docker CLI output captured ${new Date().toISOString()}\n\n$ docker compose ps\n${statusTable}\n$ docker stats --no-stream\n${resourceTable}\n\nQwen runs in native Windows Ollama; its memory/GPU usage is outside these containers.\n`;
  const destination = resolve('../runtime/docker-container-status.txt');
  writeFileSync(destination, text);
  await page.goto(pathToFileURL(destination).href);
  await expect(page.locator('body')).toContainText('healthy');
  await page.screenshot({ path: '../docs/screenshots/docker-06-running-containers.png', fullPage: true });
});

test('assistant submits a genuine live question after container recreation', async ({ page, request }) => {
  const started = Date.now();
  await page.goto('/assistant');
  await page.getByLabel('Ask an inventory question').fill('Show low-stock products');
  const queued = page.waitForResponse(response => response.url().endsWith('/api/v1/assistant/query') && response.request().method() === 'POST');
  await page.getByRole('button', { name: 'Send question' }).click();
  const runId = (await (await queued).json()).id;
  await expect(page.getByRole('link', { name: 'Inspect agent execution' }).first()).toBeVisible({ timeout: 300000 });
  const run = await (await request.get(`/api/v1/agents/runs/${runId}`)).json();
  const events = await (await request.get(`/api/v1/agents/runs/${runId}/events`)).json();
  expect(run.mode).toBe('live');
  expect(run.status).toBe('completed');
  expect(events.some((event: {event_type: string}) => event.event_type === 'fallback')).toBe(false);
  expect(run.state.completed_agents).toEqual(expect.arrayContaining(['inventory', 'insights']));
  await page.screenshot({ path: '../docs/screenshots/docker-07-assistant-live.png', fullPage: true });
  writeFileSync('../docs/docker_assistant_browser_verification.json', JSON.stringify({ recorded_at_utc: new Date().toISOString(), passed: true, run_id: runId, mode: run.mode, execution_path: run.state.completed_agents, duration_seconds: (Date.now() - started) / 1000 }, null, 2));
});
