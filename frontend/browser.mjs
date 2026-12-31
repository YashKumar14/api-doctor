import { test, expect } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { writeFileSync, unlinkSync } from 'node:fs'
import { resolve } from 'node:path'

test('isolated Windows stack, signed-in execution, administration and member access', async ({
  page,
}) => {
  const root = resolve('..')
  const project = 'doctor_ui_' + randomBytes(10).toString('hex')
  const file = resolve(root, '.venv', project + '.key')
  const env = {
    ...process.env,
    COMPOSE_PROJECT_NAME: project,
    COMPOSE_FILE: 'compose.yaml;compose.storage.yaml',
    DOCTOR_KEY_FILE: file,
  }
  const run = (cmd, args, input) =>
    execFileSync(cmd, args, {
      env,
      cwd: root,
      windowsHide: true,
      encoding: 'utf8',
      input,
      stdio: ['pipe', 'pipe', 'pipe'],
    })
  const compose = (...args) => run('docker', ['compose', ...args])
  expect(process.platform).toBe('win32')
  expect(env.DOCKER_HOST).toBeFalsy()
  expect(
    run('docker', [
      'context',
      'inspect',
      '--format',
      '{{.Endpoints.docker.Host}}',
    ]).trim(),
  ).toBe('npipe:////./pipe/dockerDesktopLinuxEngine')
  writeFileSync(file, randomBytes(32), { flag: 'wx' })
  const password = randomBytes(24).toString('base64url')
  const origin = 'http://127.0.0.1:8000'
  const button = (name) => page.getByRole('button', { name, exact: true })
  const link = (name) => page.getByRole('link', { name, exact: true })
  async function login(name) {
    await page.getByLabel('Username', { exact: true }).fill(name)
    await page.getByLabel('Password', { exact: true }).fill(password)
    await button('Sign in').click()
    await expect(button('Sign out')).toBeVisible()
  }
  try {
    compose(
      'build',
      'postgres',
      'migrate',
      'bootstrap',
      'api',
      'first',
      'second',
    )
    compose('up', '-d', '--wait', 'postgres')
    compose('run', '--rm', 'migrate')
    run(
      'docker',
      [
        'compose',
        'run',
        '-T',
        '--rm',
        'bootstrap',
        'python',
        '-c',
        'import asyncio,sys; from storage.bootstrap import provision,Database; assert asyncio.run(provision(Database(),"operator",sys.stdin.read()))',
      ],
      password,
    )
    compose('up', '-d', '--wait', 'api')
    await expect
      .poll(async () =>
        fetch(origin + '/api/v1/health')
          .then((r) => r.ok)
          .catch(() => false),
      )
      .toBe(true)
    await page.goto(origin)
    await login('operator')
    await expect(button('Send')).toBeDisabled()
    run('pwsh', ['-NoProfile', '-File', 'verify.ps1'])
    await page.reload()
    await expect(button('Send')).toBeEnabled({ timeout: 12000 })
    await button('Send').click()
    await expect(page.locator('pre')).toContainText('HTTP 200')
    await page.reload()
    await expect(page.getByText('unchecked', { exact: true })).toBeVisible()
    await link('Users').click()
    await page.getByLabel('Username', { exact: true }).fill('reader')
    await page.locator('input[type=password]').first().fill(password)
    await button('Create user').click()
    await expect(
      page.getByText('reader', { exact: false }).first(),
    ).toBeVisible()
    await link('Projects').click()
    await page.locator('summary').filter({ hasText: 'Local demo' }).click()
    await page
      .getByRole('combobox', { name: 'Account' })
      .selectOption({ label: 'reader' })
    await page
      .getByRole('combobox', { name: 'Role' })
      .selectOption({ label: 'Viewer' })
    await button('Assign role').click()
    await expect(button('Remove')).toBeVisible()
    await button('Sign out').click()
    await login('reader')
    await expect(link('Users')).toHaveCount(0)
    await expect(button('Send')).toBeDisabled()
    await expect(page.getByText('unchecked', { exact: true })).toBeVisible()
    await page.setViewportSize({ width: 375, height: 740 })
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true)
    expect(await page.evaluate(() => localStorage.length)).toBe(0)
    await button('Sign out').click()
    await page.reload()
    await expect(button('Sign in')).toBeVisible()
  } finally {
    compose('down', '-v')
    unlinkSync(file)
  }
})
