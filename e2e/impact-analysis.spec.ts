import { test, expect } from './fixtures';

test.describe('Impact Analysis', () => {
  test('should navigate to impact analysis page', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto('/impact-analysis');
    await page.waitForLoadState('networkidle');

    // Wait for the impact analysis component to load data (async useEffect calls)
    // Wait for the heading which only appears after data loads
    await page.waitForSelector('h1:has-text("Findings & Operations Impact")', { timeout: 30000 });

    // The dataset selector is a regular select with aria-label
    const datasetSelector = page.getByLabel('Impact dataset');
    await expect(datasetSelector).toBeVisible({ timeout: 10000 });

    // Check if heading appears
    const heading = page.locator('h1:has-text("Findings & Operations Impact")');
    await expect(heading).toBeVisible();
  });

  test('should show impact metrics for a dataset', async ({ authenticatedPage, datasetId }) => {
    const page = authenticatedPage;
    await page.goto('/impact-analysis');
    await page.waitForLoadState('networkidle');

    // Wait for the impact analysis component to load data (async useEffect calls)
    await page.waitForSelector('h1:has-text("Findings & Operations Impact")', { timeout: 20000 });

    // Wait for initial data load - the dataset selector is a regular select with aria-label
    const datasetSelector = page.getByLabel('Impact dataset');
    await expect(datasetSelector).toBeVisible({ timeout: 10000 });

    // Select dataset - use regular select interaction
    await datasetSelector.selectOption(datasetId);
    // Wait for data to reload
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(1000);

    // Should show impact metrics - the metrics grid shows zero values when no analysis run
    await expect(page.locator('text=Findings').first()).toBeVisible();
    await expect(page.locator('text=Operations').first()).toBeVisible();
    await expect(page.locator('text=Affected rows').first()).toBeVisible();
  });
});