// @vitest-environment jsdom
import { expect, test, vi, afterEach } from 'vitest'
import {
  render,
  screen,
  fireEvent,
  cleanup,
  waitFor,
} from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { newClient, clearSession } from './api'
import App from './App'

const id = '00000000-0000-4000-8000-000000000001'
afterEach(() => {
  cleanup()
  clearSession()
  vi.unstubAllGlobals()
  location.hash = ''
})
function setup(enabled: boolean, admin = false, guest = false, expiresIn = 900) {
  const client = newClient()
  const mock = vi.fn(async (path: string, init: RequestInit) => {
    if (path.endsWith('/refresh') && guest)
      return new Response(null, { status: 401 })
    if (path.endsWith('/refresh') || path.endsWith('/login'))
      return Response.json({ accessToken: 'synthetic', expiresIn })
    if (path.endsWith('/logout')) return new Response(null, { status: 204 })
    if (path.endsWith('/auth/me'))
      return Response.json({
        id,
        username: 'demo',
        permissions: admin ? ['users.manage'] : [],
      })
    if (path.endsWith('/projects?offset=0'))
      return Response.json([
        {
          id,
          name: 'Local demo',
          archived: false,
          slug: 'local',
          permissions: ['run.execute', 'results.read'],
        },
      ])
    if (path.endsWith('/seed'))
      return Response.json({
        revisionId: id,
        caseId: id,
        method: 'GET',
        path: '/items/1',
      })
    if (path.endsWith('/ready')) return Response.json({ enabled })
    if (path.includes('/runs?')) return Response.json({ items: [], next: null })
    if (path.endsWith('/runs') && init.method === 'POST')
      return Response.json({
        id,
        status: 200,
        elapsedMs: 3,
        verdict: 'unchecked',
        safeBody: { id: 1, quantity: 2 },
      })
    return new Response(null, { status: 403 })
  })
  vi.stubGlobal('fetch', mock)
  render(
    <QueryClientProvider client={client}>
      <App />
    </QueryClientProvider>,
  )
  return { client, mock }
}
test.each([false, true])(
  'Send requires current worker readiness %s',
  async (enabled) => {
    const { mock } = setup(enabled)
    const button = await screen.findByRole('button', { name: 'Send' })
    await waitFor(() => expect(button.hasAttribute('disabled')).toBe(!enabled))
    fireEvent.click(button)
    fireEvent.click(button)
    if (enabled) await screen.findByText(/HTTP 200/)
    expect(
      mock.mock.calls.filter(([path]) => path.endsWith('/runs')),
    ).toHaveLength(enabled ? 1 : 0)
    expect(screen.queryByRole('link', { name: 'Users' })).toBeNull()
  },
)
test('project denial hides the lab until an explicit retry succeeds', async () => {
  const { mock } = setup(true)
  const original = mock.getMockImplementation()!
  let deny!: (response: Response) => void
  const pending = new Promise<Response>((resolve) => {
    deny = resolve
  })
  mock.mockImplementation((path, init) =>
    path.endsWith('/projects?offset=0') ? pending : original(path, init),
  )
  await screen.findByText('Loading…')
  expect(screen.queryByRole('button', { name: 'Send' })).toBeNull()
  deny(new Response('private-marker', { status: 403 }))
  await screen.findByText(/Access denied/)
  expect(screen.queryByText(/private-marker/)).toBeNull()
  expect(mock.mock.calls.some(([path]) => path.endsWith('/ready'))).toBe(false)
  mock.mockImplementation(original)
  fireEvent.click(screen.getByRole('button', { name: 'Retry' }))
  await screen.findByRole('button', { name: 'Send' })
  expect(screen.queryByText(/Access denied/)).toBeNull()
})

test('protected navigation and logout clear data', async () => {
  const { client } = setup(false, true, true)
  fireEvent.change(await screen.findByLabelText('Username'), {
    target: { value: 'demo' },
  })
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'example' },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('link', { name: 'Users' })
  fireEvent.click(screen.getByRole('button', { name: 'Sign out' }))
  await screen.findByRole('button', { name: 'Sign in' })
  expect(client.getQueryData(['identity'])).toBeUndefined()
  expect(localStorage.length).toBe(0)
})

test('expired session discards protected state without replaying Send', async () => {
  const { client, mock } = setup(true, true)
  const button = await screen.findByRole('button', { name: 'Send' })
  await waitFor(() => expect(button.hasAttribute('disabled')).toBe(false))
  const original = mock.getMockImplementation()!
  mock.mockImplementation(async (path, init) =>
    path.endsWith('/runs') ? new Response(null, { status: 401 }) : original(path, init),
  )
  fireEvent.click(button)
  await screen.findByRole('button', { name: 'Sign in' })
  expect(client.getQueryData(['identity'])).toBeUndefined()
  expect(screen.queryByRole('link', { name: 'Users' })).toBeNull()
  expect(mock.mock.calls.filter(([path]) => path.endsWith('/runs'))).toHaveLength(1)
})

test('short access lifetime schedules refresh before expiry', async () => {
  const timer = vi.spyOn(window, 'setTimeout')
  try {
    setup(false, false, false, 120)
    await screen.findByRole('button', { name: 'Send' })
    expect(timer).toHaveBeenCalledWith(expect.any(Function), 96000)
  } finally {
    timer.mockRestore()
  }
})

test('invalid lifetime never loads protected resources', async () => {
  const { mock } = setup(false, false, false, 0)
  await screen.findByRole('button', { name: 'Sign in' })
  expect(mock.mock.calls.some(([path]) => path.endsWith('/auth/me'))).toBe(false)
})
