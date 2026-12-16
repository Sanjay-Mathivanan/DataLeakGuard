import { test, expect } from './fixtures';
import fs from 'fs';
import path from 'path';

test.describe('ML Pages (Model Integrity & Inference Provenance)', () => {
  test('should navigate to model integrity page', async ({ authenticatedPage }) => {
    const page = authenticatedPage;
    await page.goto('/model-integrity');
    await page.waitForLoadState('networkidle');

    // Use specific heading to avoid strict mode violation (sidebar also has "Model Integrity")
    await expect(page.locator('h1:has-text("Model Integrity & Fingerprinting")')).toBeVisible();
    await expect(page.locator('text=Upload Model Artifact')).toBeVisible();
    await expect(page.locator('text=Simulation Notice')).toBeVisible();
  });

  test('should upload a model artifact', async ({ authenticatedPage }) => {
    const page = authenticatedPage;
    await page.goto('/model-integrity');
    await page.waitForLoadState('networkidle');

    // Create a dummy ONNX file with unique name
    const tempFile = path.join(process.cwd(), `test-model-${Date.now()}.onnx`);
    fs.writeFileSync(tempFile, 'dummy onnx content');

    try {
      // Get CSRF token from Playwright's cookie context
      const cookies = await page.context().cookies();
      const csrfCookie = cookies.find(c => c.name === 'dlg_csrf');
      const csrfToken = csrfCookie?.value || '';

      // Read file content for upload
      const fileContent = fs.readFileSync(tempFile);

      // Upload using Playwright's request API with multipart form data
      // Similar to dataset upload in fixtures.ts - correct endpoint is /model-artifacts
      const uploadResult = await page.request.post('/api/v1/model-artifacts', {
        multipart: {
          file: {
            name: 'test-model.onnx',
            mimeType: 'application/octet-stream',
            buffer: fileContent
          },
          name: 'Test Model',
          version: '1.0.0'
        },
        headers: {
          'X-CSRF-Token': csrfToken
        }
      });

      console.log('Model upload result:', uploadResult.status(), uploadResult.statusText());
      const body = await uploadResult.json().catch(() => null);
      console.log('Model upload body:', body);

      if (uploadResult.status() !== 200 && uploadResult.status() !== 201) {
        throw new Error(`Upload failed: ${uploadResult.status()} ${uploadResult.statusText()} - ${JSON.stringify(body)}`);
      }

      // Refresh the page to see the uploaded model
      await page.reload();
      await page.waitForLoadState('networkidle');

      // Wait for modal to close and list to update - wait for the model to appear in the table
      await expect(page.locator('text=Test Model').first()).toBeVisible({ timeout: 15000 });
      await expect(page.locator('text=1.0.0').first()).toBeVisible({ timeout: 15000 });
    } finally {
      if (fs.existsSync(tempFile)) {
        fs.unlinkSync(tempFile);
      }
    }
  });

  test('should verify model artifact', async ({ authenticatedPage }) => {
    const page = authenticatedPage;
    await page.goto('/model-integrity');
    await page.waitForLoadState('networkidle');

    // Upload a model first using API
    const tempFile = path.join(process.cwd(), `test-model-verify-${Date.now()}.onnx`);
    fs.writeFileSync(tempFile, 'dummy onnx content for verify');

    try {
      // Get CSRF token from Playwright's cookie context
      const cookies = await page.context().cookies();
      const csrfCookie = cookies.find(c => c.name === 'dlg_csrf');
      const csrfToken = csrfCookie?.value || '';

      // Read file content for upload
      const fileContent = fs.readFileSync(tempFile);

      // Upload using Playwright's request API with multipart form data
      // Correct endpoint is /model-artifacts
      const uploadResult = await page.request.post('/api/v1/model-artifacts', {
        multipart: {
          file: {
            name: 'verify-model.onnx',
            mimeType: 'application/octet-stream',
            buffer: fileContent
          },
          name: 'Verify Model',
          version: '1.0.0'
        },
        headers: {
          'X-CSRF-Token': csrfToken
        }
      });

      console.log('Model upload result:', uploadResult.status(), uploadResult.statusText());
      const uploadBody = await uploadResult.json().catch(() => null);
      console.log('Model upload body:', uploadBody);

      if (uploadResult.status() !== 200 && uploadResult.status() !== 201) {
        throw new Error(`Upload failed: ${uploadResult.status()} ${uploadResult.statusText()} - ${JSON.stringify(uploadBody)}`);
      }

      // Refresh the page to see the uploaded model
      await page.reload();
      await page.waitForLoadState('networkidle');

      // Wait for model to appear in list
      await expect(page.locator('text=Verify Model').first()).toBeVisible({ timeout: 15000 });

      // Click verify button - there's a "Verify" button in the table row
      // This triggers a frontend fetch call, not a direct page.request
      const row = page.getByRole('row').filter({ hasText: 'Verify Model' }).first();
      await row.getByRole('button', { name: 'Verify', exact: true }).click();
      // Agreement on file bytes is not behavioral verification.
      await expect(row).toContainText('PARTIAL');
      await expect(page.getByText('PASS · Overall: PARTIAL', { exact: false })).toBeVisible();
    } finally {
      if (fs.existsSync(tempFile)) {
        fs.unlinkSync(tempFile);
      }
    }
  });

  test('should navigate to inference provenance page', async ({ authenticatedPage }) => {
    const page = authenticatedPage;
    await page.goto('/inference-provenance');
    await page.waitForLoadState('networkidle');

    // Use specific heading to avoid strict mode violation (sidebar also has "Inference Provenance")
    await expect(page.locator('h1:has-text("Inference Provenance Metadata")')).toBeVisible();
    // "Save Provenance Metadata" appears as both h3 and button - use the button
    await expect(page.getByRole('button', { name: 'Save Provenance Metadata' })).toBeVisible();
    await expect(page.locator('text=Simulation Notice')).toBeVisible();
  });

  test('should create provenance record', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto('/inference-provenance');
    await page.waitForLoadState('networkidle');

    // The form uses regular select elements, not comboboxes
    // Select dataset - first select element (no aria-label, use label text)
    await page.selectOption('select >> nth=0', datasetId);

    // Fill input filename
    await page.fill('input[aria-label="Input asset name"]', 'test-input.csv');

    // Select model artifact (if available) - second select element
    const modelSelect = page.locator('select').nth(1);
    const options = await modelSelect.locator('option').count();
    if (options > 1) {
      await modelSelect.selectOption({ index: 1 });
    }

    // Fill preprocessing
    await page.fill('input[aria-label="Preprocessing specification"]', 'standard scaling');

    // Click Save Provenance Metadata button
    await page.getByRole('button', { name: 'Save Provenance Metadata' }).click({ force: true });
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(3000);

    // Verify the form submission completed - the button should be enabled again
    await expect(page.getByRole('button', { name: 'Save Provenance Metadata' })).toBeEnabled({ timeout: 10000 });
    // The historical ledger section should be visible
    await expect(page.locator('text=Historical Provenance Ledger')).toBeVisible();
  });
});
