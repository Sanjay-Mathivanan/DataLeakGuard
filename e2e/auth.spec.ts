import { test, expect } from './fixtures';

test.describe('Authentication', () => {
  test('should register a new user and redirect to dashboard', async ({ page }) => {
    const email = `newuser-${Date.now()}@example.test`;
    const password = 'TestPass123!';
    const fullName = 'New User';

    const consoleErrors: string[] = [];
    const pageErrors: string[] = [];

    page.on('console', msg => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });

    page.on('pageerror', error => {
      pageErrors.push(error.message);
    });

    // Listen for network requests
    page.on('response', response => {
      if (response.url().includes('/auth/register')) {
        console.log('REGISTER RESPONSE:', response.status(), response.statusText());
      }
    });

    page.on('request', request => {
      if (request.url().includes('/auth/register')) {
        console.log('REGISTER REQUEST:', request.method(), request.url());
      }
    });

    // Reset rate limits before registration
    await page.request.post('http://localhost:8001/api/v1/auth/_test/reset-rate-limits');

    await page.goto('/register');
    await expect(page).toHaveURL(/\/register/);

    await page.fill('input[type="text"]', fullName);
    await page.fill('input[type="email"]', email);

    const passwordInputs = page.locator('input[type="password"]');
    await passwordInputs.nth(0).fill(password);
    await passwordInputs.nth(1).fill(password);

    await page.check('input[type="checkbox"]');

    // Click the submit button
    await page.click('button[type="submit"]');

    // Wait for response
    await page.waitForTimeout(3000);

    // Print any errors
    console.log('CONSOLE ERRORS:', consoleErrors);
    console.log('PAGE ERRORS:', pageErrors);

    // Check current URL
    console.log('CURRENT URL:', page.url());

    // Check for any toast messages
    const toasts = await page.evaluate(() => {
      const toastContainer = document.querySelector('.fixed.bottom-4.right-4');
      if (toastContainer) {
        return Array.from(toastContainer.children).map(el => el.textContent);
      }
      return [];
    });
    console.log('TOASTS:', toasts);

    await expect(page).toHaveURL('/dashboard');
    await expect(page.getByRole('heading', { name: 'Security overview' })).toBeVisible();
  });

  test('should login with existing credentials', async ({ authenticatedPage }) => {
    await expect(authenticatedPage).toHaveURL('/dashboard');
    await expect(authenticatedPage.getByRole('heading', { name: 'Security overview' })).toBeVisible();
  });

  test('should logout and redirect to login', async ({ authenticatedPage }) => {
    // Click sign out button in sidebar
    await authenticatedPage.click('button[title="Sign Out"]');
    await authenticatedPage.waitForURL('/login');
    await expect(authenticatedPage).toHaveURL('/login');
  });

  test('should reject invalid login credentials', async ({ page }) => {
    await page.goto('/login');
    await page.waitForLoadState('networkidle');
    await page.fill('input[type="email"]', 'nonexistent@example.test');
    await page.fill('input[type="password"]', 'wrongpassword');
    await page.click('button[type="submit"]');

    // Check for error toast - title "Login Failed" with message "Invalid email or password"
    await expect(page.locator('text=Login Failed')).toBeVisible({ timeout: 10000 });
    await expect(page.locator('text=Invalid email or password')).toBeVisible({ timeout: 10000 });
  });

  test('should protect dashboard route from unauthenticated access', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForURL('/login');
    await expect(page).toHaveURL('/login');
  });
});
