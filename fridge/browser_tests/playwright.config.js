const { defineConfig } = require('@playwright/test');

module.exports = defineConfig({
  testDir: './tests',
  fullyParallel: false,
  reporter: 'list',
  use: {
    browserName: 'chromium',
    channel: 'msedge',
    headless: false,
    screenshot: 'only-on-failure',
    trace: 'on-first-retry',
  },
});