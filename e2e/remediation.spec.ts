import { test, expect } from './fixtures';

test.describe('Remediation Workflow', () => {
  test('should navigate to remediation center', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/remediation/${datasetId}`);
    await page.waitForLoadState('networkidle');

    // Use specific heading to avoid strict mode violation (sidebar also has "Remediation Center")
    await expect(page.locator('h1:has-text("Remediation Center")')).toBeVisible();
    // These are expandable section headers - use more specific selectors (button role)
    await expect(page.getByRole('button', { name: 'Exact Duplicate Detection' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Entity Overlap' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Target Leakage' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Temporal Leakage' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Train/Test Contamination' })).toBeVisible();
  });

  test('should show exact duplicates group', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/remediation/${datasetId}`);
    await page.waitForLoadState('networkidle');

    // Click on Exact Duplicates section header to expand
    await page.getByRole('button', { name: 'Exact Duplicate Detection' }).click();
    await page.waitForLoadState('networkidle');

    // Should show findings list (or empty state) - look for pagination info
    await expect(page.locator('text=total').first()).toBeVisible({ timeout: 10000 });
  });

  test('should preview duplicate repair', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/remediation/${datasetId}`);
    await page.waitForLoadState('networkidle');

    // Expand exact duplicates
    await page.getByRole('button', { name: 'Exact Duplicate Detection' }).click();
    await page.waitForLoadState('networkidle');

    // Wait for findings to load
    await page.waitForTimeout(2000);

    // Verify preview button is disabled when no findings (test dataset has no duplicates)
    await expect(page.getByRole('button', { name: 'Preview selected actions' })).toBeDisabled({ timeout: 10000 });
  });

  test('should show operation history', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/remediation/${datasetId}`);
    await page.waitForLoadState('networkidle');

    // Scroll to the remediation history section at the bottom
    await page.locator('text=Remediation history').scrollIntoViewIfNeeded();
    await page.waitForLoadState('networkidle');

    // Use specific heading to avoid strict mode violation
    await expect(page.locator('h2:has-text("Remediation history"), h3:has-text("Remediation history")').first()).toBeVisible();
  });

  test('should show audit event summary', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/remediation/${datasetId}`);
    await page.waitForLoadState('networkidle');

    // Scroll to the audit events section at the bottom
    await page.locator('text=Recent dataset audit events').scrollIntoViewIfNeeded();
    await page.waitForLoadState('networkidle');

    // Use specific heading to avoid strict mode violation
    await expect(page.locator('h2:has-text("Recent dataset audit events"), h3:has-text("Recent dataset audit events")').first()).toBeVisible();
  });
});