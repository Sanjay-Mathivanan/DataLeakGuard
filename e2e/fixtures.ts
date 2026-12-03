import { test as base, Page, BrowserContext } from '@playwright/test';
import fs from 'fs';
import path from 'path';

interface TestFixtures {
  authenticatedPage: Page;
  testUser: { email: string; password: string; fullName: string };
  datasetId: string;
}

export const test = base.extend<TestFixtures>({
  testUser: async ({}, use) => {
    const email = `test-${Date.now()}-${Math.random().toString(36).slice(2)}@example.test`;
    const password = 'TestPass123!';
    const fullName = 'Test User';
    await use({ email, password, fullName });
  },

  authenticatedPage: async ({ page, testUser }, use) => {
    // Reset rate limits before registration
    await page.request.post('http://localhost:8001/api/v1/auth/_test/reset-rate-limits');

    // Register and login
    await page.goto('/register');
    await page.waitForLoadState('networkidle');

    // Fill registration form
    await page.fill('input[type="text"]', testUser.fullName);
    await page.fill('input[type="email"]', testUser.email);

    // Fill password fields - use placeholder to distinguish
    const passwordInputs = page.locator('input[type="password"]');
    await passwordInputs.nth(0).fill(testUser.password);
    await passwordInputs.nth(1).fill(testUser.password);

    await page.check('input[type="checkbox"]');
    await page.click('button[type="submit"]');

    // Wait for redirect to dashboard
    await page.waitForURL('/dashboard');
    await page.waitForLoadState('networkidle');

    await use(page);
  },

  datasetId: async ({ authenticatedPage }, use) => {
    // Upload a test dataset
    const page = authenticatedPage;
    await page.goto('/datasets');
    await page.waitForLoadState('networkidle');

    // Create a simple test CSV file
    const csvContent = `id,feature1,feature2,target,split
1,0.5,0.3,0,train
2,0.7,0.2,1,train
3,0.3,0.8,0,test
4,0.9,0.1,1,test
5,0.4,0.6,0,train
6,0.6,0.4,1,train
7,0.2,0.9,0,test
8,0.8,0.5,1,test`;

    // Use unique temp file name to avoid race conditions
    const tempFile = path.join(process.cwd(), `test-data-${Date.now()}-${Math.random().toString(36).slice(2)}.csv`);
    fs.writeFileSync(tempFile, csvContent);

    try {
      // Click upload button (first one - the header button, not empty state)
      await page.locator('button:has-text("Upload Dataset")').first().click();
      // Wait for modal to appear
      await page.waitForSelector('h3:has-text("Upload Dataset")', { state: 'visible', timeout: 10000 });
      // Wait for file input to be present (may be hidden)
      await page.waitForSelector('input[type="file"]', { state: 'attached' });

      // Fill dataset details (defaults: Tabular Data, CSV are pre-selected)
      await page.waitForSelector('input[placeholder*="name" i]', { state: 'attached', timeout: 10000 });
      await page.fill('input[placeholder*="name" i]', 'Test Dataset');

      // Textarea has placeholder "Optional description of this dataset."
      await page.waitForSelector('textarea[placeholder*="description" i]', { state: 'attached', timeout: 10000 });
      await page.fill('textarea[placeholder*="description" i]', 'Test dataset for E2E testing');

      // Get CSRF token from Playwright's cookie context (HttpOnly cookies are accessible here)
      const cookies = await page.context().cookies();
      const csrfCookie = cookies.find(c => c.name === 'dlg_csrf');
      const csrfToken = csrfCookie?.value || '';
      console.log('CSRF TOKEN FROM PLAYWRIGHT:', csrfToken);

      // Read file content for upload
      const fileContent = fs.readFileSync(tempFile);

      // Upload using Playwright's request API with multipart form data
      const uploadResult = await page.request.post('/api/v1/datasets', {
        multipart: {
          file: {
            name: 'test-data.csv',
            mimeType: 'text/csv',
            buffer: fileContent
          },
          name: 'Test Dataset',
          type: 'tabular',
          format: 'csv',
          description: 'Test dataset for E2E testing'
        },
        headers: {
          'X-CSRF-Token': csrfToken
        }
      });

      const body = await uploadResult.json().catch(() => null);
      console.log('UPLOAD RESULT:', JSON.stringify({ status: uploadResult.status(), statusText: uploadResult.statusText(), body }, null, 2));

      if (uploadResult.status() !== 200 && uploadResult.status() !== 201) {
        throw new Error(`Upload failed: ${uploadResult.status()} ${uploadResult.statusText()} - ${JSON.stringify(body)}`);
      }

      // Navigate to dataset detail page using the returned ID
      const datasetId = body.id;
      await page.goto(`/datasets/${datasetId}`);
      await page.waitForLoadState('networkidle');

      await use(datasetId);
    } finally {
      // Cleanup temp file
      if (fs.existsSync(tempFile)) {
        fs.unlinkSync(tempFile);
      }
    }
  },
});

export { expect } from '@playwright/test';