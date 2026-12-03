import { test, expect } from './fixtures';

test.describe('Reports Workflow', () => {
  test('should navigate to reports page', async ({ authenticatedPage }) => {
    const page = authenticatedPage;
    await page.goto('/reports');
    await page.waitForLoadState('networkidle');

    // Use specific heading to avoid strict mode violation (sidebar also has "Reports")
    // Page heading is "Dataset Integrity Reports"
    await expect(page.locator('h1:has-text("Dataset Integrity Reports")')).toBeVisible();
    // Button is "Generate Report" - initially disabled until dataset selected
    await expect(page.getByRole('button', { name: 'Generate Report' })).toBeVisible();
    // Dataset selector is a regular select element with aria-label="Report dataset"
    await expect(page.locator('select[aria-label="Report dataset"]')).toBeVisible();
  });

  test('should generate a new report', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto('/reports');
    await page.waitForLoadState('networkidle');

    // Select dataset from select element - this enables the Generate Report button
    await page.selectOption('select[aria-label="Report dataset"]', datasetId);

    // Generate report (button is now enabled)
    await page.getByRole('button', { name: 'Generate Report' }).click({ force: true });
    await page.waitForLoadState('networkidle');

    // Should navigate to report detail page (auto-navigates after generation)
    // Check for the report detail page heading
    await expect(page.locator('h1:has-text("Persisted Dataset Integrity Snapshot")')).toBeVisible({ timeout: 15000 });
  });

  test('should view report details', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto('/reports');
    await page.waitForLoadState('networkidle');

    // Generate a report first
    await page.selectOption('select[aria-label="Report dataset"]', datasetId);
    await page.getByRole('button', { name: 'Generate Report' }).click({ force: true });
    await page.waitForLoadState('networkidle');

    // The page auto-navigates to the report detail page after generation
    // Check if we're on the report detail page
    await expect(page.locator('h1:has-text("Persisted Dataset Integrity Snapshot")')).toBeVisible({ timeout: 15000 });
  });

  test('should download report as JSON', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto('/reports');
    await page.waitForLoadState('networkidle');

    // Generate a report first
    await page.selectOption('select[aria-label="Report dataset"]', datasetId);
    await page.getByRole('button', { name: 'Generate Report' }).click({ force: true });
    await page.waitForLoadState('networkidle');

    // Should be on report detail page now
    // Click download JSON button (labeled "JSON" in the top action bar)
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'JSON' }).click();
    const download = await downloadPromise;

    // Verify download
    expect(download.suggestedFilename()).toContain('.json');
  });

  test('should download report as HTML', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto('/reports');
    await page.waitForLoadState('networkidle');

    // Generate a report first
    await page.selectOption('select[aria-label="Report dataset"]', datasetId);
    await page.getByRole('button', { name: 'Generate Report' }).click({ force: true });
    await page.waitForLoadState('networkidle');

    // Should be on report detail page now
    // Click download HTML button (labeled "HTML" in the top action bar)
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'HTML' }).click();
    const download = await downloadPromise;

    // Verify download
    expect(download.suggestedFilename()).toContain('.html');
  });
});