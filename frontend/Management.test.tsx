// @vitest-environment jsdom
import { afterEach, expect, test, vi } from 'vitest'
import {
  cleanup,
  fireEvent,
  render,
  renderHook,
  screen,
  waitFor,
} from '@testing-library/react'
import { QueryClientProvider } from '@tanstack/react-query'
import { newClient, useEdit } from './api'
import { Users, Projects, Roles, Audit, Permissions } from './Management'

const id = '00000000-0000-4000-8000-000000000001'
const tables: Record<string, unknown[]> = {
  users: [
    {
      id,
      username: 'person',
      displayName: 'Person',
      active: true,
      admin: false,
    },
  ],
  roles: [
    {
      id,
      label: 'Custom',
      code: 'custom',
      builtIn: false,
      scope: 'project',
      permissions: ['project.read'],
    },
    {
      id: '00000000-0000-0000-0000-00000000000a',
      label: 'Admin',
      code: 'admin',
      builtIn: true,
      scope: 'system',
      permissions: null,
    },
  ],
  permissions: [
    { id, code: 'project.read', scope: 'project', description: 'Read' },
    {
      id: '00000000-0000-0000-0000-00000000000a',
      code: 'users.manage',
      scope: 'system',
      description: 'Reserved',
    },
  ],
  projects: [{ id, name: 'Example', slug: 'example', archived: false }],
  members: [{ userId: id, roleId: id, username: 'person', label: 'Custom' }],
  audit: [
    { id, action: 'login', outcome: 'success', created_at: '2026-12-31' },
  ],
}
function setup(View: typeof Users, data = tables) {
  const mock = vi.fn(async (path: string, init: RequestInit) => {
    const table = path.split('?')[0].split('/').pop() ?? ''
    if (init.method === 'GET') return Response.json(data[table])
    return init.method === 'POST' && !path.endsWith('password')
      ? Response.json({ id })
      : new Response(null, { status: 204 })
  })
  vi.stubGlobal('fetch', mock)
  render(
    <QueryClientProvider client={newClient()}>
      <View actor={id} />
    </QueryClientProvider>,
  )
  return async (path: string, method: string) =>
    waitFor(() =>
      expect(mock).toHaveBeenCalledWith(
        '/api/v1/admin/' + path,
        expect.objectContaining({ method }),
      ),
    )
}
const click = (name: string) => fireEvent.click(screen.getByText(name))
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})
test('project grants exclude reserved permissions', async () => {
  const sent = setup(Roles)
  await screen.findByText('Reserved global access')
  expect(screen.queryByText('users.manage')).toBeNull()
  expect(screen.getByText('Delete unused role')).toBeTruthy()
  click('Save permissions')
  await sent('roles/' + id + '/permissions', 'PUT')
  click('Rename')
  await sent('roles/' + id, 'PATCH')
})
test('built-in project roles keep their edit controls without deletion', async () => {
  setup(Roles, {
    ...tables,
    roles: [
      { id, code: 'viewer', label: 'Viewer', builtIn: true, scope: 'project', permissions: [] },
    ],
  })
  await screen.findByText('Save permissions')
  expect(screen.queryByText('Delete unused role')).toBeNull()
})
test('manage accounts and toggle status', async () => {
  const sent = setup(Users)
  await screen.findByText('Disable')
  click('Disable')
  await sent('users/' + id, 'PATCH')
  vi.stubGlobal('confirm', () => true)
  await waitFor(() =>
    expect(screen.getByText('Grant Admin').hasAttribute('disabled')).toBe(
      false,
    ),
  )
  click('Grant Admin')
  await sent('users/' + id + '/roles', 'PUT')
})
test('archive and change project membership', async () => {
  const sent = setup(Projects)
  fireEvent.click(await screen.findByText('Example'))
  await screen.findByText('Remove')
  expect(screen.queryByText('Admin')).toBeNull()
  click('Archive')
  await sent('projects/' + id, 'PATCH')
  click('Remove')
  await sent('projects/' + id + '/members/' + id, 'DELETE')
})
test('only project permission descriptions are editable', async () => {
  const sent = setup(Permissions)
  await screen.findByText('Reserved')
  expect(screen.getAllByText('Update')).toHaveLength(1)
  click('Update')
  await sent('permissions/' + id, 'PATCH')
})
test('audit renders the outcome', async () => {
  setup(Audit)
  await screen.findByText('login')
  expect(screen.getByText('success')).toBeTruthy()
})

test('audit requests only the selected page', async () => {
  const rows = Array.from({ length: 50 }, (_, i) => ({
    action: "login", outcome: "success", created_at: "2026-12-31",
    id: id.slice(0, -2) + String(i).padStart(2, '0'),
  }))
  const sent = setup(Audit, { ...tables, audit: rows })
  await screen.findAllByText('login')
  expect(fetch).toHaveBeenCalledTimes(1)
  click('Next')
  await sent('audit?offset=50', 'GET')
  click('Previous')
  expect(screen.getByText('Page 1')).toBeTruthy()
})

test('admin credentials stay out of mutation variables', async () => {
  const client = newClient()
  vi.stubGlobal('fetch', vi.fn(async () => new Response(null, { status: 204 })))
  const { result } = renderHook(useEdit, {
    wrapper: ({ children }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    ),
  })
  const edit = { path: 'users/' + id + '/password', method: 'POST' as const,
    body: { password: 'synthetic-marker' } }
  const first = result.current.submit(edit)
  await expect(result.current.submit(edit)).rejects.toMatchObject({ status: 409 })
  await first
  expect(fetch).toHaveBeenCalledTimes(1)
  expect(client.getMutationCache().getAll().map(m => m.state.variables)).toEqual([undefined])
})
