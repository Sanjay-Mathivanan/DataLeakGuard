import { test, expect } from './fixtures';
import fs from 'fs';
import path from 'path';

test.describe('Dataset Management', () => {
  test('should upload a new dataset', async ({ authenticatedPage }) => {
    const page = authenticatedPage;
    await page.goto('/datasets');
    await page.waitForLoadState('networkidle');

    // Create test CSV content
    const csvContent = `id,feature1,feature2,target,split
1,0.5,0.3,0,train
2,0.7,0.2,1,train
3,0.3,0.8,0,test
4,0.9,0.1,1,test`;

    // Write to temp file
    const tempFile = path.join(process.cwd(), 'test-upload.csv');
    fs.writeFileSync(tempFile, csvContent);

    try {
      // Read file content for upload
      const fileContent = fs.readFileSync(tempFile);

      // Get CSRF token from Playwright's cookie context
      const cookies = await page.context().cookies();
      const csrfCookie = cookies.find(c => c.name === 'dlg_csrf');
      const csrfToken = csrfCookie?.value || '';

      // Upload using Playwright's request API with multipart form data (same as fixture)
      const uploadResult = await page.request.post('/api/v1/datasets', {
        multipart: {
          file: {
            name: 'test-upload.csv',
            mimeType: 'text/csv',
            buffer: fileContent
          },
          name: 'Uploaded Test Dataset',
          type: 'tabular',
          format: 'csv',
          description: 'Test dataset uploaded via E2E'
        },
        headers: {
          'X-CSRF-Token': csrfToken
        }
      });

      const body = await uploadResult.json().catch(() => null);
      expect(uploadResult.status()).toBe(201);
      expect(body).toBeTruthy();
      expect(body.name).toBe('Uploaded Test Dataset');

      // Navigate to dataset detail page using the returned ID
      const datasetId = body.id;
      await page.goto(`/datasets/${datasetId}`);
      await page.waitForLoadState('networkidle');

      // Verify dataset details are shown
      await expect(page.locator('h1:has-text("Uploaded Test Dataset")')).toBeVisible();
      await expect(page.locator('text=Test dataset uploaded via E2E')).toBeVisible();
    } finally {
      if (fs.existsSync(tempFile)) {
        fs.unlinkSync(tempFile);
      }
    }
  });

  test('should list datasets on dashboard', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    // Should see the dataset in the list
    await expect(page.locator('text=Test Dataset')).toBeVisible();
  });

  test('should view dataset details', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/datasets/${datasetId}`);
    await page.waitForLoadState('networkidle');

    // Use heading for dataset name to avoid strict mode violation
    await expect(page.locator('h1:has-text("Test Dataset")')).toBeVisible();
    await expect(page.locator('button:has-text("Feature Profiles")')).toBeVisible();
    await expect(page.locator('button:has-text("Distribution & Splits")')).toBeVisible();
    await expect(page.locator('button:has-text("Analysis")')).toBeVisible();
    await expect(page.locator('button:has-text("Audit History")')).toBeVisible();
  });

  test('should show feature profiles tab', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/datasets/${datasetId}`);
    await page.waitForLoadState('networkidle');

    await page.click('button:has-text("Feature Profiles")');
    await page.waitForLoadState('networkidle');

    // Should show column profiles - use specific table header buttons
    await expect(page.locator('button:has-text("Column name")')).toBeVisible();
    await expect(page.locator('button:has-text("Data type")')).toBeVisible();
    await expect(page.locator('button:has-text("Missing count")')).toBeVisible();
  });

  test('should show distribution & splits tab', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/datasets/${datasetId}`);
    await page.waitForLoadState('networkidle');

    await page.click('button:has-text("Distribution & Splits")');
    await page.waitForLoadState('networkidle');

    // Use heading for split info - actual heading is "Distribution & Split Information"
    await expect(page.locator('h3:has-text("Distribution & Split Information")')).toBeVisible();
    // The split data is shown in the feature profiles tab, not here
    await expect(page.locator('text=Split counts are unavailable')).toBeVisible();
  });
});