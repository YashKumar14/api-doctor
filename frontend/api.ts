import { useRef } from 'react'
import { z } from 'zod'
import {
  QueryClient,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'

const id = z.guid() // Migration seeds include stable UUIDs without RFC version bits.
const rights = z.array(z.string())
export const person = z.object({
  id,
  username: z.string(),
  permissions: rights,
})
export const project = z.object({
  id,
  name: z.string(),
  slug: z.string(),
  archived: z.boolean(),
})
export const assigned = project.extend({ permissions: rights })
export const account = z.object({
  id,
  username: z.string(),
  displayName: z.string().nullable(),
  active: z.boolean(),
  admin: z.boolean(),
})
export const role = z.object({
  id,
  code: z.string(),
  label: z.string(),
  scope: z.enum(['system', 'project']),
  permissions: rights.nullable(),
  builtIn: z.boolean(),
})
export const permission = z.object({
  id,
  code: z.string(),
  scope: z.enum(['system', 'project']),
  description: z.string(),
})
export const membership = z.object({
  userId: id,
  roleId: id,
  label: z.string(),
  username: z.string(),
})
export const seed = z.object({
  revisionId: id,
  caseId: id,
  method: z.literal('GET'),
  path: z.literal('/items/1'),
})
const run = z.object({
  id,
  status: z.number().nullable(),
  safeBody: z.object({ id: z.number(), quantity: z.number() }).optional(),
  elapsedMs: z.number(),
  error: z.string().optional(),
  verdict: z.enum(['pass', 'fail', 'unchecked', 'error']),
})
export const history = z.object({ items: z.array(run), next: id.nullable() })
export const audit = z.object({
  id,
  action: z.string(),
  outcome: z.string(),
  created_at: z.string(),
})
export type Person = z.infer<typeof person>
export type Project = z.infer<typeof assigned>
type Method = 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'
export class Failure extends Error {
  constructor(readonly status: number) {
    super(
      (
        {
          401: 'Sign in again or check your credentials.',
          403: 'Access denied. Check your permissions or current password.',
          404: 'Resource unavailable.',
          409: 'This change conflicts with existing data or would remove the last administrator.',
          422: 'Check the values and try again.',
          429: 'Too many requests. Wait a minute.',
          503: 'Service unavailable. Check storage and worker verification.',
        } as Record<number, string>
      )[status] ?? 'Request failed.',
    )
  }
}
let access = ''
let generation = 0
export function clearSession() {
  access = ''
  generation++
}
async function request<T>(
  path: string,
  schema: z.ZodType<T>,
  method: Method = 'GET',
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const current = generation
  const headers = new Headers()
  if (access) headers.set('Authorization', 'Bearer ' + access)
  if (method !== 'GET') headers.set('Content-Type', 'application/json')
  const response = await fetch('/api/v1' + path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
    credentials: 'same-origin',
    cache: 'no-store',
    redirect: 'error',
  })
  if (current !== generation) throw new Failure(401)
  if (!response.ok) {
    if (response.status === 401 && access)
      window.dispatchEvent(new Event('expired'))
    throw new Failure(response.status)
  }
  const result = schema.parse(
    response.status === 204 ? undefined : await response.json(),
  )
  if (current !== generation) throw new Failure(401)
  return result
}
export const keys = {
  me: ['identity'] as const,
  resource: (actor: string, path: string) =>
    ['resources', actor, path] as const,
}
export function newClient() {
  return new QueryClient({
    defaultOptions: {
      queries: { gcTime: 0, retry: false, staleTime: 0, refetchOnWindowFocus: true },
      mutations: { retry: false, gcTime: 0, networkMode: 'always' },
    },
  })
}
const empty = z.undefined()
export const sessionChannel =
  typeof BroadcastChannel === 'undefined'
    ? null
    : new BroadcastChannel('doctor-session')
function notifyTabs() {
  sessionChannel?.postMessage('changed')
}
async function serialize<T>(action: () => Promise<T>): Promise<T> {
  if (navigator.locks)
    return navigator.locks.request('api-doctor-session', action)
  return action()
}
export async function signIn(form?: FormData) {
  const start = generation
  const enter = async () => {
    if (start !== generation) throw new Failure(401)
    const result = await request(
      form ? '/auth/login' : '/auth/refresh',
      z.object({
        accessToken: z.string().min(1),
        expiresIn: z.number().int().positive().max(900),
      }),
      'POST',
      form ? Object.fromEntries(form) : {},
    )
    access = result.accessToken
    if (form) notifyTabs()
    return { expiresIn: result.expiresIn }
  }
  return serialize(enter)
}
export const signOut = () =>
  serialize(async () => {
    await request('/auth/logout', empty, 'POST', {})
    notifyTabs()
  })
export const changePassword = (form: FormData) =>
  serialize(async () => {
    await request('/auth/password', empty, 'POST', Object.fromEntries(form))
    notifyTabs()
  })
export function useIdentity(enabled: boolean) {
  return useQuery({
    queryKey: keys.me,
    queryFn: ({ signal }) =>
      request('/auth/me', person, 'GET', undefined, signal),
    enabled,
    refetchInterval: 30000,
  })
}
export function useResource<T>(
  actor: string,
  path: string,
  schema: z.ZodType<T>,
  enabled = true,
  interval?: number,
) {
  return useQuery({
    queryKey: keys.resource(actor, path),
    queryFn: ({ signal }) => request(path, schema, 'GET', undefined, signal),
    enabled,
    refetchInterval: interval ?? false,
  })
}
const pageSize = 50
const maxOffset = 100000
export function useAuditPage(actor: string, offset: number) {
  const query = useResource(actor, '/admin/audit?offset=' + offset, z.array(audit), true, 30000)
  return { query, pageSize, maxOffset }
}
export function useList<T>(
  actor: string,
  path: string,
  schema: z.ZodType<T>,
  enabled = true,
) {
  return useQuery({
    queryKey: keys.resource(actor, path),
    enabled,
    refetchInterval: 30000,
    queryFn: async ({ signal }) => {
      const rows: T[] = []
      for (let offset = 0; offset <= maxOffset; offset += pageSize) {
        const page = await request(
          path + '?offset=' + offset,
          z.array(schema),
          'GET',
          undefined,
          signal,
        )
        rows.push(...page)
        if (page.length < pageSize) return rows
      }
      throw new Error('List limit reached')
    },
  })
}
export type Edit = {
  path: string
  method: Exclude<Method, 'GET'>
  body?: unknown
}
export function useEdit() {
  const client = useQueryClient()
  // Mutation variables survive settlement while observed. Keep credentials out.
  const pending = useRef<Edit | null>(null)
  const busy = useRef(false)
  const mutation = useMutation({
    mutationFn: () => {
      if (!pending.current) throw new Failure(409)
      const { path, method, body } = pending.current
      pending.current = null
      return request(
        '/admin/' + path,
        z.union([z.object({ id }), empty]),
        method,
        body,
      )
    },
    onSuccess: async () => {
      await client.invalidateQueries()
    },
  })
  async function submit(edit: Edit) {
    if (busy.current) throw new Failure(409)
    busy.current = true
    pending.current = edit
    try {
      return await mutation.mutateAsync()
    } finally {
      pending.current = null
      busy.current = false
    }
  }
  return { submit, error: mutation.error, isPending: mutation.isPending }
}
export function useSend(projectId: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (revisionId: string) =>
      request('/projects/' + projectId + '/runs', run, 'POST', {
        revisionId,
        variant: 'normal',
      }),
    onSettled: async () => {
      await client.invalidateQueries({ queryKey: ['resources'] })
    },
  })
}
export const ready = z.object({ enabled: z.boolean() })
