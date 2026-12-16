# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: analysis.spec.ts >> Analysis Workflow >> should configure analysis with existing split
- Location: e2e\analysis.spec.ts:16:3

# Error details

```
Test timeout of 30000ms exceeded while setting up "authenticatedPage".
```

```
Error: page.waitForLoadState: Test timeout of 30000ms exceeded.
```

# Page snapshot

```yaml
- generic [ref=e4]:
  - generic [ref=e9]:
    - heading "DataLeakGuard-CV" [level=2] [ref=e10]
    - paragraph [ref=e11]: Evidence-Based Integrity Assurance
  - generic [ref=e12]:
    - heading "Create an Account" [level=3] [ref=e13]
    - paragraph [ref=e14]: Register your operator credentials to access the ML assurance console.
  - generic [ref=e15]:
    - generic [ref=e16]:
      - generic [ref=e17]: Full Name
      - textbox "Dr. Jordan Hayes" [ref=e22]
    - generic [ref=e23]:
      - generic [ref=e24]: Email
      - textbox "j.hayes@lab.edu" [ref=e29]
    - generic [ref=e30]:
      - generic [ref=e31]: Password
      - generic [ref=e32]:
        - textbox "••••••••••••" [ref=e36]
        - button "Show password" [ref=e37]
    - generic [ref=e41]:
      - generic [ref=e42]: Confirm Password
      - generic [ref=e43]:
        - textbox "••••••••••••" [ref=e47]
        - button "Show confirm password" [ref=e48]
    - generic [ref=e52]:
      - checkbox "I agree to the Terms & Conditions and understand that DataLeakGuard-CV provides project-defined integrity assurance diagnostics." [ref=e53] [cursor=pointer]
      - generic [ref=e54] [cursor=pointer]: I agree to the Terms & Conditions and understand that DataLeakGuard-CV provides project-defined integrity assurance diagnostics.
    - button "Register" [ref=e55] [cursor=pointer]
  - paragraph [ref=e60]:
    - text: Already have an account?
    - link "Login" [ref=e61] [cursor=pointer]:
      - /url: /login
```

# Test source

```ts
  1   | import { test as base, Page, BrowserContext } from '@playwright/test';
  2   | import fs from 'fs';
  3   | import path from 'path';
  4   | 
  5   | interface TestFixtures {
  6   |   authenticatedPage: Page;
  7   |   testUser: { email: string; password: string; fullName: string };
  8   |   datasetId: string;
  9   | }
  10  | 
  11  | export const test = base.extend<TestFixtures>({
  12  |   testUser: async ({}, use) => {
  13  |     const email = `test-${Date.now()}-${Math.random().toString(36).slice(2)}@example.test`;
  14  |     const password = 'TestPass123!';
  15  |     const fullName = 'Test User';
  16  |     await use({ email, password, fullName });
  17  |   },
  18  | 
  19  |   authenticatedPage: async ({ page, testUser }, use) => {
  20  |     // Reset rate limits before registration
  21  |     await page.request.post('http://localhost:8001/api/v1/auth/_test/reset-rate-limits');
  22  | 
  23  |     // Register and login
  24  |     await page.goto('/register');
> 25  |     await page.waitForLoadState('networkidle');
      |                ^ Error: page.waitForLoadState: Test timeout of 30000ms exceeded.
  26  | 
  27  |     // Fill registration form
  28  |     await page.fill('input[type="text"]', testUser.fullName);
  29  |     await page.fill('input[type="email"]', testUser.email);
  30  | 
  31  |     // Fill password fields - use placeholder to distinguish
  32  |     const passwordInputs = page.locator('input[type="password"]');
  33  |     await passwordInputs.nth(0).fill(testUser.password);
  34  |     await passwordInputs.nth(1).fill(testUser.password);
  35  | 
  36  |     await page.check('input[type="checkbox"]');
  37  |     await page.click('button[type="submit"]');
  38  | 
  39  |     // Wait for redirect to dashboard
  40  |     await page.waitForURL('/dashboard');
  41  |     await page.waitForLoadState('networkidle');
  42  | 
  43  |     await use(page);
  44  |   },
  45  | 
  46  |   datasetId: async ({ authenticatedPage }, use) => {
  47  |     // Upload a test dataset
  48  |     const page = authenticatedPage;
  49  |     await page.goto('/datasets');
  50  |     await page.waitForLoadState('networkidle');
  51  | 
  52  |     // Create a simple test CSV file
  53  |     const csvContent = `id,feature1,feature2,target,split
  54  | 1,0.5,0.3,0,train
  55  | 2,0.7,0.2,1,train
  56  | 3,0.3,0.8,0,test
  57  | 4,0.9,0.1,1,test
  58  | 5,0.4,0.6,0,train
  59  | 6,0.6,0.4,1,train
  60  | 7,0.2,0.9,0,test
  61  | 8,0.8,0.5,1,test`;
  62  | 
  63  |     // Use unique temp file name to avoid race conditions
  64  |     const tempFile = path.join(process.cwd(), `test-data-${Date.now()}-${Math.random().toString(36).slice(2)}.csv`);
  65  |     fs.writeFileSync(tempFile, csvContent);
  66  | 
  67  |     try {
  68  |       // Click upload button (first one - the header button, not empty state)
  69  |       await page.locator('button:has-text("Upload Dataset")').first().click();
  70  |       // Wait for modal to appear
  71  |       await page.waitForSelector('h3:has-text("Upload Dataset")', { state: 'visible', timeout: 10000 });
  72  |       // Wait for file input to be present (may be hidden)
  73  |       await page.waitForSelector('input[type="file"]', { state: 'attached' });
  74  | 
  75  |       // Fill dataset details (defaults: Tabular Data, CSV are pre-selected)
  76  |       await page.waitForSelector('input[placeholder*="name" i]', { state: 'attached', timeout: 10000 });
  77  |       await page.fill('input[placeholder*="name" i]', 'Test Dataset');
  78  | 
  79  |       // Textarea has placeholder "Optional description of this dataset."
  80  |       await page.waitForSelector('textarea[placeholder*="description" i]', { state: 'attached', timeout: 10000 });
  81  |       await page.fill('textarea[placeholder*="description" i]', 'Test dataset for E2E testing');
  82  | 
  83  |       // Get CSRF token from Playwright's cookie context (HttpOnly cookies are accessible here)
  84  |       const cookies = await page.context().cookies();
  85  |       const csrfCookie = cookies.find(c => c.name === 'dlg_csrf');
  86  |       const csrfToken = csrfCookie?.value || '';
  87  |       console.log('CSRF TOKEN FROM PLAYWRIGHT:', csrfToken);
  88  | 
  89  |       // Read file content for upload
  90  |       const fileContent = fs.readFileSync(tempFile);
  91  | 
  92  |       // Upload using Playwright's request API with multipart form data
  93  |       const uploadResult = await page.request.post('/api/v1/datasets', {
  94  |         multipart: {
  95  |           file: {
  96  |             name: 'test-data.csv',
  97  |             mimeType: 'text/csv',
  98  |             buffer: fileContent
  99  |           },
  100 |           name: 'Test Dataset',
  101 |           type: 'tabular',
  102 |           format: 'csv',
  103 |           description: 'Test dataset for E2E testing'
  104 |         },
  105 |         headers: {
  106 |           'X-CSRF-Token': csrfToken
  107 |         }
  108 |       });
  109 | 
  110 |       const body = await uploadResult.json().catch(() => null);
  111 |       console.log('UPLOAD RESULT:', JSON.stringify({ status: uploadResult.status(), statusText: uploadResult.statusText(), body }, null, 2));
  112 | 
  113 |       if (uploadResult.status() !== 200 && uploadResult.status() !== 201) {
  114 |         throw new Error(`Upload failed: ${uploadResult.status()} ${uploadResult.statusText()} - ${JSON.stringify(body)}`);
  115 |       }
  116 | 
  117 |       // Navigate to dataset detail page using the returned ID
  118 |       const datasetId = body.id;
  119 |       await page.goto(`/datasets/${datasetId}`);
  120 |       await page.waitForLoadState('networkidle');
  121 | 
  122 |       await use(datasetId);
  123 |     } finally {
  124 |       // Cleanup temp file
  125 |       if (fs.existsSync(tempFile)) {
```