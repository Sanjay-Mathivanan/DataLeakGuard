# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: analysis.spec.ts >> Analysis Workflow >> should navigate to analysis setup page
- Location: e2e\analysis.spec.ts:4:3

# Error details

```
Test timeout of 30000ms exceeded while setting up "datasetId".
```

```
Error: apiRequestContext.post: Test timeout of 30000ms exceeded.
Call log:
  - → POST http://localhost:3000/api/v1/datasets
    - user-agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.8078.4 Safari/537.36
    - accept: */*
    - accept-encoding: gzip,deflate,br
    - X-CSRF-Token: MeTFduwlKxE4YqQhnbVxT0YOjYcVl4wPUI6zi11mKQc
    - content-type: multipart/form-data; boundary=----WebKitFormBoundaryU9qdSd05aSTyYUH3
    - content-length: 781
    - cookie: dlg_session=I3sLnWuMqpptfrKOEsCO_NOGQWGkkYrtSEDZpWodQD3MRVV8PpgZpyfFBwWonK2q; dlg_csrf=MeTFduwlKxE4YqQhnbVxT0YOjYcVl4wPUI6zi11mKQc

```

# Page snapshot

```yaml
- generic [ref=f1e3]:
  - complementary [ref=f1e4]:
    - generic [ref=f1e5]:
      - link "DataLeakGuard-CV Evidence-Based Integrity Assurance" [ref=f1e7] [cursor=pointer]:
        - /url: /dashboard
        - generic [ref=f1e11]:
          - generic [ref=f1e12]: DataLeakGuard-CV
          - generic [ref=f1e13]: Evidence-Based Integrity Assurance
      - generic [ref=f1e15]:
        - generic [ref=f1e16]: Framework Core
        - generic [ref=f1e17]: Detect → Repair
      - navigation [ref=f1e18]:
        - link "Dashboard" [ref=f1e19] [cursor=pointer]:
          - /url: /dashboard
        - link "Datasets & Integrity Workflows" [ref=f1e26] [cursor=pointer]:
          - /url: /datasets
        - link "Model Integrity" [ref=f1e32] [cursor=pointer]:
          - /url: /model-integrity
        - link "Inference Provenance" [ref=f1e37] [cursor=pointer]:
          - /url: /inference-provenance
        - link "Model Evaluation" [ref=f1e42] [cursor=pointer]:
          - /url: /model-evaluation
        - link "Distribution Shift" [ref=f1e45] [cursor=pointer]:
          - /url: /distribution-shift
        - link "Partition Distribution" [ref=f1e52] [cursor=pointer]:
          - /url: /distribution-analysis
        - link "Impact Analysis" [ref=f1e55] [cursor=pointer]:
          - /url: /impact-analysis
        - link "Assurance Reports" [ref=f1e60] [cursor=pointer]:
          - /url: /reports
        - link "Profile & Account History" [ref=f1e65] [cursor=pointer]:
          - /url: /account
    - generic [ref=f1e71]:
      - generic [ref=f1e72]:
        - generic [ref=f1e73]: TE
        - generic [ref=f1e74]:
          - paragraph [ref=f1e75]: Test User
          - paragraph [ref=f1e76]: test-1796102836970-ch83hq1i8r@example.test
      - button "Sign Out" [ref=f1e77]
  - generic [ref=f1e81]:
    - banner [ref=f1e82]:
      - navigation [ref=f1e85]:
        - link "DLG-CV" [ref=f1e86] [cursor=pointer]:
          - /url: /dashboard
        - generic [ref=f1e93]: Datasets
      - button "Search pipeline, dataset... /" [ref=f1e95]:
        - generic [ref=f1e99]: Search pipeline, dataset...
        - generic [ref=f1e100]: /
      - generic [ref=f1e101]:
        - button "Notifications" [ref=f1e103]
        - button "Integrity Framework Help" [ref=f1e107]
        - generic [ref=f1e111]:
          - generic [ref=f1e112]: TE
          - generic [ref=f1e113]: Test User
          - button "Sign Out" [ref=f1e114]
    - main [ref=f1e118]:
      - generic [ref=f1e119]:
        - generic [ref=f1e120]:
          - generic [ref=f1e121]:
            - heading "Datasets" [level=1] [ref=f1e122]
            - paragraph [ref=f1e123]: Upload and analyze datasets for ML integrity risks, train-test contamination, and CV duplicates.
          - button "Upload Dataset" [ref=f1e124]
        - generic [ref=f1e127]:
          - textbox "Search datasets by name, format, or description..." [ref=f1e132]: Test Dataset
          - generic [ref=f1e134]:
            - button "All Types" [ref=f1e135]
            - button "Tabular" [ref=f1e136]
            - button "Vision (CV)" [ref=f1e137]
        - generic [ref=f1e138]:
          - heading "No datasets found" [level=4] [ref=f1e144]
          - paragraph [ref=f1e145]: No datasets matched your current search filters. You can upload a new dataset to begin.
          - button "Upload Dataset" [ref=f1e146]
        - generic [ref=f1e148]:
          - button [ref=f1e149]
          - generic [ref=f1e158]:
            - heading "Upload Dataset" [level=3] [ref=f1e159]
            - paragraph [ref=f1e160]: Register tabular or computer vision partitions for analysis.
          - generic [ref=f1e161]:
            - generic [ref=f1e162]:
              - paragraph [ref=f1e166]: Drag and drop files here, or click to browse
              - paragraph [ref=f1e167]: "Supported formats: CSV or XLSX tables, and ZIP image archives"
            - generic [ref=f1e168]:
              - generic [ref=f1e169]: Dataset Identifier Name
              - textbox "e.g. Clinical-Trial-Phase3-Biomarkers" [ref=f1e170]
            - generic [ref=f1e171]:
              - generic [ref=f1e172]:
                - generic [ref=f1e173]: Dataset Type
                - combobox [ref=f1e174]:
                  - option "Tabular Data" [selected]
                  - option "Computer Vision"
              - generic [ref=f1e175]:
                - generic [ref=f1e176]: Format Specification
                - combobox [ref=f1e177]:
                  - option "CSV (.csv)" [selected]
                  - option "Excel Spreadsheet (.xlsx)"
            - generic [ref=f1e178]: Sample counts and profile metadata are derived from the uploaded file. Upload does not create train/test splits.
            - generic [ref=f1e179]:
              - generic [ref=f1e180]: Audit Notes / Description
              - textbox "Optional description of this dataset." [active] [ref=f1e181]: Test dataset for E2E testing
            - generic [ref=f1e182]:
              - button "Cancel" [ref=f1e183]
              - button "Register & Ingest" [ref=f1e184]
    - contentinfo [ref=f1e185]:
      - generic [ref=f1e186]: DataLeakGuard-CV · Evidence-Based Integrity Assurance
      - generic [ref=f1e187]: Project-defined evaluation framework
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
  25  |     await page.waitForLoadState('networkidle');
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
> 93  |       const uploadResult = await page.request.post('/api/v1/datasets', {
      |                                               ^ Error: apiRequestContext.post: Test timeout of 30000ms exceeded.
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
  126 |         fs.unlinkSync(tempFile);
  127 |       }
  128 |     }
  129 |   },
  130 | });
  131 | 
  132 | export { expect } from '@playwright/test';
```