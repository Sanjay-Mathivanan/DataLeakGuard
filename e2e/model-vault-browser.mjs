// Real Chromium clicks, native file selection and backend checks; no HTTP mocks.
import { chromium, expect } from '@playwright/test';
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import path from 'node:path';
import { once } from 'node:events';
import { randomUUID } from 'node:crypto';

if (!process.argv[2]) throw Error('Pass a disposable frontend production build directory');
const server = spawn('python', ['-B', 'e2e/model-vault-server.py', process.argv[2]],
  { windowsHide: true, stdio: ['ignore', 'pipe', 'inherit'] });
let browser;
try {
  const lines = createInterface({ input: server.stdout });
  const [message] = await Promise.race([once(lines, 'line'), once(server, 'exit').then(() => {
    throw Error('Isolated backend did not start');
  })]);
  const [ready, origin, root] = message.split('\t');
  if (ready !== 'READY') throw Error('Unexpected startup message');
  browser = await chromium.launch();
  const page = await browser.newPage({ baseURL: origin });
  page.setDefaultTimeout(60000);
  await expect.poll(async () => (await page.request.get('/api/v1/health').catch(() => null))?.status()).toBe(200);
  const registered = await page.request.post('/api/v1/auth/register', {
    headers: { Origin: origin },
    data: { display_name: 'Vault QA', email: `${randomUUID()}@example.test`, password: randomUUID() }
  });
  expect(registered.status()).toBe(201);
  await page.goto('/model-integrity');
  for (const suffix of ['onnx', 'pth', 'pt', 'torchscript']) {
    const name = `Vault QA ${suffix}`;
    await page.getByRole('button', { name: 'Register model' }).click();
    await page.locator('input[type=file]').setInputFiles(path.join(root, `fixture.${suffix}`));
    await page.getByPlaceholder('Artifact name').fill(name);
    await page.getByRole('button', { name: 'Register Artifact' }).click();
    const row = page.getByRole('button', {name: new RegExp(name)});
    await expect(row).toContainText('NOT CHECKED');
    await row.click();
    await page.getByRole('button', {name: 'Verify file', exact: true}).click();
    await expect(row).toContainText('PASS');
    await page.reload();
    await row.click();
    await page.getByRole('button', {name: 'File check history', exact: true}).click();
    await expect(page.getByText('PASS / Overall: PARTIAL', { exact: false })).toBeVisible();
    await page.getByRole('button', {name: 'Behavior & drift', exact: true}).click();
    const panel = page.getByRole('region', { name: 'Model behavioral verification' });
    const pytorch = suffix === 'pt' || suffix === 'pth';
    const tensor = values => ({ dtype: 'float32', shape: [values.length, 1], values });
    const vectors = [{ id: 'fixed-probe', inputs: { [pytorch ? 'input' : 'x']: tensor([2, -1]) } }];
    const request = { architecture: pytorch ? 'linear-f32-v1' : null, vectors };
    const run = async (button, route) => {
      const response = page.waitForResponse(r => r.url().endsWith(route) && r.request().method() === 'POST');
      await panel.getByRole('button', { name: button, exact: true }).click();
      const actual = await response;
      expect(actual.ok()).toBeTruthy();
      const body = await actual.json();
      await expect(panel.getByTestId('behavior-result')).toContainText(body.status);
      return body;
    };
    await panel.getByText('1. Run a prediction in isolation', {exact:true}).click();
    await panel.getByLabel('Inference request JSON').fill(JSON.stringify(request));
    const inference = await run('Execute inference', '/inference');
    expect(inference.data.inference).toBe('PASS');
    const expected = suffix === 'onnx' ? { dict: { twice: tensor([4, -2]) } } : tensor([4, -2]);
    expect(inference.data.vectors[0].output).toEqual(expected);
    const golden = { ...request, name: 'QA probes', version: '1',
      vectors: [{ ...vectors[0], expected }],
      tolerance: { absolute: 1e-6, relative: 1e-6 },
      drift_thresholds: [{ metric: 'max_absolute', threshold: .01, direction: 'gt' }] };
    await panel.getByText('2. Approve golden tests and a reference fingerprint', {exact:true}).click();
    await panel.getByLabel('Golden-vector set JSON').fill(JSON.stringify(golden));
    const approve = async () => {
      await panel.getByLabel('Approval reason').fill('Explicit approval of deterministic QA probes');
      await panel.getByRole('checkbox').check();
    };
    await approve();
    const set = await run('Register golden-vector set', '/golden-sets');
    expect(set.status).toBe('APPROVED');
    await expect(panel.getByLabel('Approved vector set')).toHaveValue(set.id);
    await approve();
    const baseline = await run('Generate approved fingerprint', '/fingerprints');
    expect(baseline.status).toBe('APPROVED');
    await expect(panel.getByLabel('Approved fingerprint baseline')).toHaveValue(baseline.id);
    const check = await run('Verify golden vectors & fingerprint', '/behavior/verify');
    expect(check.status).toBe('VERIFIED');
    expect(check.data.golden_vectors).toBe('PASS');
    expect(check.data.fingerprint).toBe('MATCH');
    const drift = await run('Run drift analysis', '/drift');
    expect(drift.data.drift.status).toBe('NO_DRIFT_DETECTED');
    await page.reload();
    await row.click();
    await page.getByRole('button', {name: 'Behavior & drift', exact: true}).click();
    await expect(panel.getByTestId('behavior-summary')).toContainText('Overall: VERIFIED');
    await expect(panel.getByTestId('behavior-history')).toContainText('model_drift');
    await expect(panel.getByLabel('Approved fingerprint baseline')).toHaveValue(baseline.id);
    console.log(`PASS ${suffix}: real upload/hash/inference/approved baseline/golden verification/drift and reload`);
    if (suffix === 'pth') {
      await panel.getByText('1. Run a prediction in isolation', {exact:true}).click();
      await panel.getByLabel('Inference request JSON').fill(JSON.stringify({
        ...request, vectors: [{ id: 'wrong-shape', inputs: { input: { dtype: 'float32', shape: [1, 2], values: [1, 2] } } }]
      }));
      const bad = await run('Execute inference', '/inference');
      expect(bad.status).toBe('ERROR');
      expect(bad.data.vectors[0].status).toBe('ERROR');
      console.log('PASS incompatible input: persisted execution ERROR, not a passing comparison');
    }
  }
  await page.getByRole('button', { name: 'Register model' }).click();
  await page.locator('input[type=file]').setInputFiles({name:'bad.xyz', mimeType:'application/octet-stream',buffer:Buffer.from([0])});
  await page.getByPlaceholder('Artifact name').fill('invalid');
  await page.getByRole('button', { name: 'Register Artifact' }).click();
  await expect(page.getByText('Artifact Upload Failed')).toBeVisible();
  console.log('PASS unsupported upload: rejected in actual browser workflow');
  console.log('RESULT 6 scenarios passed, 0 failed, 0 skipped');
} finally {
  await browser?.close();
  server.kill();
}
