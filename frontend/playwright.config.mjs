import { defineConfig } from '@playwright/test'
export default defineConfig({
  testMatch: 'browser.mjs',
  workers: 1,
  retries: 0,
  timeout: 300000,
  use: {
    actionTimeout: 10000,
    channel: 'chrome',
    headless: true,
    trace: 'off',
    screenshot: 'off',
    video: 'off',
  },
})
