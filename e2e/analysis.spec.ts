import { test, expect } from './fixtures';

test.describe('Analysis Workflow', () => {
  test('should navigate to analysis setup page', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/analysis-setup/${datasetId}`);
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1:has-text("Analysis Setup")')).toBeVisible();
    // UI shows "Target / outcome" not "Target Column"
    await expect(page.locator('text=Target / outcome')).toBeVisible();
    await expect(page.locator('text=Entity / identifier')).toBeVisible();
    await expect(page.locator('text=Train/test split strategy')).toBeVisible();
  });

  test('should configure analysis with existing split', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/analysis-setup/${datasetId}`);
    await page.waitForLoadState('networkidle');

    // Select target column - click the recommendation button directly (no dialog)
    await page.getByRole('button', { name: 'Use target' }).click({ force: true });
    // Wait for selection to update (status changes from "missing" to column name)
    await expect(page.locator('article:has-text("Target / outcome") >> text=Selection:').first()).not.toHaveText('Selection: missing', { timeout: 10000 });

    // Select entity column - click recommendation button directly
    await page.getByRole('button', { name: 'Use id' }).click({ force: true });
    await expect(page.locator('article:has-text("Entity / identifier") >> text=Selection:').first()).not.toHaveText('Selection: missing', { timeout: 10000 });

    // Select split strategy - existing (click the radio button for "Use an existing split")
    await page.getByRole('radio', { name: 'Use an existing split' }).click({ force: true });

    // Wait for split column button to be enabled
    await page.locator('article:has-text("Train/test split column") >> button:has-text("Choose a column")').waitFor({ state: 'visible' });

    // Select split column - click recommendation button directly (no dialog)
    await page.getByRole('button', { name: 'Use split' }).click({ force: true });
    await expect(page.locator('article:has-text("Train/test split column") >> text=Selection:').first()).not.toHaveText('Selection: missing', { timeout: 10000 });

    // Confirm configuration - check the confirmation checkbox first
    await page.check('input[type="checkbox"]:near(:text("reviewed these exact selections"))');
    await page.getByRole('button', { name: 'Continue to Analysis' }).click();
    await page.waitForLoadState('networkidle');

    // Should redirect to analysis page
    await page.waitForURL(/\/analysis\/[a-f0-9-]+/);
    await expect(page.locator('h1:has-text("Leakage Analysis")')).toBeVisible();
    // Verify we're on the analysis page for the correct dataset
    await expect(page.locator('text=Test Dataset')).toBeVisible();
  });

  test('should run leakage analysis', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/analysis/${datasetId}`);
    await page.waitForLoadState('networkidle');

    // Click Findings tab to trigger/view analysis results
    await page.getByRole('button', { name: 'Findings' }).click();
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(5000); // Give time for analysis to complete

    // Should show findings - check for Findings heading
    await expect(page.getByRole('heading', { name: 'Findings' })).toBeVisible({ timeout: 30000 });
  });

  test('should display persisted findings', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto(`/analysis/${datasetId}`);
    await page.waitForLoadState('networkidle');

    // Click on persisted findings tab - might be "Findings" tab
    await page.getByRole('button', { name: 'Findings' }).click();
    await page.waitForLoadState('networkidle');

    // Should show findings browser - use more specific selector
    await expect(page.getByRole('heading', { name: 'Findings' })).toBeVisible();
  });
});