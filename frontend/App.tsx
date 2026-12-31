import { useEffect, useState, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import {
  sessionChannel,
  assigned,
  clearSession,
  changePassword,
  history,
  ready,
  seed,
  signIn,
  signOut,
  useIdentity,
  useList,
  useResource,
  useSend,
  type Project,
  type Person,
} from './api'
import { Brand, Button, Alert, Form, Password, Load } from './ui'
import { Users, Roles, Projects, Permissions, Audit } from './Management'

function Lab({ actor, project }: { actor: string; project: Project }) {
  const base = '/projects/' + project.id
  const sample = project.slug === 'local'
  const fixture = useResource(actor, base + '/seed', seed, sample)
  const canSend =
    sample &&
    !project.archived &&
    ['run.execute', 'results.read'].every((code) =>
      project.permissions.includes(code),
    )
  const gate = useResource(actor, base + '/ready', ready, canSend, 5000)
  const records = useResource(
    actor,
    base + '/runs?caseId=' + fixture.data?.caseId,
    history,
    Boolean(fixture.data) && project.permissions.includes('results.read'),
  )
  const send = useSend(project.id)
  const lock = useRef(false)
  const unlocked =
    canSend &&
    gate.data?.enabled === true &&
    !gate.error &&
    !gate.isFetching &&
    !fixture.error
  async function submit() {
    if (lock.current || !unlocked || !fixture.data) return
    lock.current = true
    try {
      const refreshed = await gate.refetch()
      if (!refreshed.error && refreshed.data?.enabled)
        await send.mutateAsync(fixture.data.revisionId)
    } catch {
      /* Error rendered by the mutation state. */
    } finally {
      lock.current = false
    }
  }
  return (
    <>
      <section>
        <div className="row">
          <h2>{project.name}</h2>
          <span className="badge">
            {project.archived ? 'Archived' : 'Synthetic only'}
          </span>
        </div>
        {project.archived && (
          <p role="status">Archived project. History is read-only.</p>
        )}
        {!sample ? (
          <p>
            No sample operation in this project. The bundled fixture belongs to
            Local demo.
          </p>
        ) : (
          <>
            <Load query={fixture} />
            {fixture.data && (
              <div className="request row">
                <span className="verb">{fixture.data.method}</span>
                <code>{fixture.data.path}</code>
                <Button
                  onClick={() => void submit()}
                  disabled={!unlocked || send.isPending}
                >
                  {send.isPending ? 'Sending…' : 'Send'}
                </Button>
              </div>
            )}
            <small role="status">
              {!canSend
                ? 'Read only'
                : gate.error
                  ? 'Worker readiness unavailable'
                  : unlocked
                    ? 'Workers verified'
                    : 'Send locked · verify worker isolation'}
            </small>
            <Alert error={send.error} />
            <h3>Response</h3>
            <pre aria-live="polite">
              {send.data
                ? (send.data.error ??
                  'HTTP ' +
                    send.data.status +
                    '\n' +
                    JSON.stringify(send.data.safeBody, null, 2))
                : 'No response yet'}
            </pre>
            <small>
              Local fixture execution + IPC ·{' '}
              {send.data ? send.data.elapsedMs.toFixed(3) + ' ms' : '—'}
            </small>
          </>
        )}
      </section>
      {sample &&
        fixture.data &&
        project.permissions.includes('results.read') && (
          <section>
            <h2>Recent runs</h2>
            <Load query={records} />
            {!records.error &&
              records.data?.items.map((r) => (
                <div className="row" key={r.id}>
                  <code>{r.status ?? r.error}</code>
                  <span>{r.verdict}</span>
                  <small>{r.elapsedMs.toFixed(3)} ms</small>
                </div>
              ))}
            {!records.error && records.data?.items.length === 0 && (
              <p role="status">No saved runs yet.</p>
            )}
          </section>
        )}
    </>
  )
}

const panels = [
  { title: 'Projects', permission: 'projects.manage', View: Projects },
  { title: 'Users', permission: 'users.manage', View: Users },
  { title: 'Roles', permission: 'roles.manage', View: Roles },
  { title: 'Permissions', permission: 'permissions.manage', View: Permissions },
  { title: 'Audit', permission: 'audit.read', View: Audit },
]
function Workspace({ user, exit }: { user: Person; exit: () => void }) {
  const [logoutFailed, setLogoutFailed] = useState(false)
  const [route, setRoute] = useState(location.hash.slice(1))
  const [selected, select] = useState('')
  const client = useQueryClient()
  const projects = useList(user.id, '/projects', assigned)
  const current =
    projects.data?.find((p) => p.id === selected) ?? projects.data?.[0]
  const menus = panels.filter((m) => user.permissions.includes(m.permission))
  const panel = menus.find((m) => m.title === route)
  useEffect(() => {
    const change = () => setRoute(location.hash.slice(1))
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  function link(title: string) {
    return (
      <a
        key={title}
        aria-current={(route || 'Workspace') === title ? 'page' : undefined}
        href={'#' + title}
      >
        {title}
      </a>
    )
  }
  return (
    <div className="shell">
      <aside>
        <Brand />
        <nav aria-label="Main">
          {link('Workspace')}
          {menus.length > 0 && <small>Administration</small>}
          {menus.map((m) => link(m.title))}
          {link('Account')}
        </nav>
        <div className="identity">
          <b>{user.username}</b>
          <Button
            variant="quiet"
            onClick={() =>
              void signOut().then(exit, () => setLogoutFailed(true))
            }
          >
            Sign out
          </Button>
          {logoutFailed && (
            <span role="alert">Sign out failed. Retry before leaving.</span>
          )}
        </div>
      </aside>
      <main>
        <small className="eyebrow">Local workspace</small>
        <h1>
          {panel?.title ?? (route === 'Account' ? 'Account' : 'Request lab')}
        </h1>
        {panel ? (
          <panel.View key={panel.title} actor={user.id} />
        ) : route === 'Account' ? (
          <section>
            <h2>Change password</h2>
            <p>This ends all your sessions.</p>
            <Form
              label="Change password"
              submit={async (d) => {
                await changePassword(d)
                exit()
              }}
            >
              <Password current />
              <Password />
            </Form>
          </section>
        ) : (
          <>
            <Load query={projects} />
            {projects.data &&
              !projects.error &&
              (current ? (
                <>
                  <label className="selector">
                    Project
                    <select
                      value={current.id}
                      onChange={(e) => {
                        client.removeQueries({
                          predicate: (q) =>
                            String(q.queryKey[2]).startsWith('/projects/'),
                        })
                        select(e.target.value)
                      }}
                    >
                      {projects.data.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <Lab
                    key={[
                      current.id,
                      current.archived,
                      ...current.permissions,
                    ].join(':')}
                    actor={user.id}
                    project={current}
                  />
                </>
              ) : (
                <section>
                  <h2>No accessible projects</h2>
                  <p>Ask an administrator to assign a project role.</p>
                </section>
              ))}
          </>
        )}
      </main>
    </div>
  )
}
export default function App() {
  const client = useQueryClient()
  const [state, setState] = useState<
    'checking' | 'guest' | { expiresIn: number }
  >('checking')
  const me = useIdentity(typeof state === 'object')
  function exit() {
    clearSession()
    client.clear()
    location.hash = ''
    setState('guest')
  }
  useEffect(() => {
    const expire = () => {
      clearSession()
      client.clear()
      setState('guest')
    }
    window.addEventListener('expired', expire)
    const channel = sessionChannel
    if (channel) channel.onmessage = expire
    void signIn().then(setState, expire)
    return () => {
      if (channel) channel.onmessage = null
      window.removeEventListener('expired', expire)
    }
  }, [client])
  useEffect(() => {
    if (typeof state !== 'object') return
    // A partial final minute belongs to the absolute session deadline.
    const finalSeconds = state.expiresIn < 60
    const delay = state.expiresIn * 1000 * (finalSeconds ? 1 : 0.8)
    const timer = window.setTimeout(() => {
      if (finalSeconds) {
        window.dispatchEvent(new Event('expired'))
        return
      }
      void signIn().then(
        (session) => {
          setState(session)
          void client.invalidateQueries()
        },
        () => window.dispatchEvent(new Event('expired')),
      )
    }, delay)
    return () => window.clearTimeout(timer)
  }, [client, state])
  if (typeof state === 'object' && me.data && !me.error)
    return <Workspace key={me.data.id} user={me.data} exit={exit} />
  return (
    <main className="login">
      <Brand />
      {state === 'guest' ? (
        <section>
          <small className="eyebrow">Local workspace</small>
          <h1>Sign in</h1>
          <p>Use your API Doctor account to access your projects.</p>
          <Form
            label="Sign in"
            submit={async (data) => {
              setState(await signIn(data))
            }}
          >
            <label>
              Username
              <input
                name="username"
                autoComplete="username"
                required
                maxLength={64}
              />
            </label>
            <label>
              Password
              <input
                name="password"
                type="password"
                autoComplete="current-password"
                required
                maxLength={128}
              />
            </label>
          </Form>
        </section>
      ) : state === 'checking' ? (
        <p role="status">Checking session…</p>
      ) : (
        <Load query={me} />
      )}
    </main>
  )
}
