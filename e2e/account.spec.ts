import { test, expect } from './fixtures';

test.describe('Account Page', () => {
  test('should navigate to account page', async ({ authenticatedPage }) => {
    const page = authenticatedPage;
    await page.goto('/account');
    await page.waitForLoadState('networkidle');

    await expect(page.locator('h1:has-text("Profile & Account History")')).toBeVisible();
    await expect(page.locator('h2:has-text("Account profile")')).toBeVisible();
  });

  test('should display user email', async ({ authenticatedPage, testUser }) => {
    const page = authenticatedPage;
    await page.goto('/account');
    await page.waitForLoadState('networkidle');

    await expect(page.locator(`text=${testUser.email}`)).toBeVisible();
  });

  test('should show password change form', async ({ authenticatedPage }) => {
    const page = authenticatedPage;
    await page.goto('/account');
    await page.waitForLoadState('networkidle');

    // Click change password
    await page.click('button:has-text("Change Password")');
    await page.waitForLoadState('networkidle');

    // Verify password change form is visible
    await expect(page.locator('text=Current password')).toBeVisible();
    await expect(page.locator('text=New password (at least 12 characters)')).toBeVisible();
    await expect(page.locator('button:has-text("Change password")')).toBeVisible();
  });
});