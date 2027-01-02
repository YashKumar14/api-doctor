import { useState } from 'react'
import {
  account,
  useAuditPage,
  permission,
  project,
  membership,
  role,
  useList,
  useEdit,
  type Edit,
} from './api'
import { Alert, Button, Form, Load, Password, field } from './ui'

type Props = { actor: string }
function useActions() {
  const action = useEdit()
  function act(edit: Edit) {
    if (action.isPending) return
    void action.submit(edit).catch(() => {
      // Alert below renders the mutation error.
    })
  }
  return {
    act,
    save: action.submit,
    busy: action.isPending,
    error: <Alert error={action.error} />,
  }
}

export function Users({ actor }: Props) {
  const list = useList(actor, '/admin/users', account)
  const { act, save, busy, error } = useActions()
  return (
    <>
      <section>
        <h2>Create user</h2>
        <Form
          label="Create user"
          reset
          submit={(data) =>
            save({
              path: 'users',
              method: 'POST',
              body: Object.fromEntries(data),
            })
          }
        >
          <label>
            Username
            <input
              name="username"
              autoComplete="off"
              required
              pattern="[a-z0-9][a-z0-9_.\-]{0,63}"
            />
          </label>
          <Password />
        </Form>
      </section>
      <section>
        <h2>Accounts</h2>
        <Load query={list} />
        {error}
        {!list.error &&
          list.data?.map((user) => {
            const path = 'users/' + user.id
            return (
              <details key={user.id}>
                <summary>
                  {user.username}{' '}
                  <small>
                    {user.admin ? 'Global Admin' : 'Project access'} ·{' '}
                    {user.active ? 'Active' : 'Disabled'}
                  </small>
                </summary>
                <div className="row">
                  <Button
                    variant="quiet"
                    disabled={busy}
                    onClick={() =>
                      act({
                        path,
                        method: 'PATCH',
                        body: { active: !user.active },
                      })
                    }
                  >
                    {user.active ? 'Disable' : 'Enable'}
                  </Button>
                  <Button
                    variant="quiet"
                    disabled={busy}
                    onClick={() => {
                      if (
                        confirm(
                          'Change global administrator access for ' +
                            user.username +
                            '? This ends their sessions.',
                        )
                      )
                        act({
                          path: path + '/roles',
                          method: 'PUT',
                          body: { admin: !user.admin },
                        })
                    }}
                  >
                    {user.admin ? 'Revoke Admin' : 'Grant Admin'}
                  </Button>
                </div>
                <Form
                  label="Update name"
                  submit={(d) =>
                    save({ path, method: 'PATCH', body: Object.fromEntries(d) })
                  }
                >
                  <label>
                    Display name
                    <input
                      name="displayName"
                      defaultValue={user.displayName ?? ''}
                      maxLength={100}
                      required
                    />
                  </label>
                </Form>
                <Form
                  label="Reset password"
                  reset
                  submit={(d) =>
                    save({
                      path: path + '/password',
                      method: 'POST',
                      body: Object.fromEntries(d),
                    })
                  }
                >
                  <Password />
                </Form>
              </details>
            )
          })}
      </section>
    </>
  )
}

export function Roles({ actor }: Props) {
  const roles = useList(actor, '/admin/roles', role)
  const permissions = useList(actor, '/admin/permissions', permission)
  const { act, save, busy, error } = useActions()
  function choices(selected: string[] = []) {
    return (
      <fieldset>
        <legend>Project permissions</legend>
        <div className="options">
          {permissions.data
            ?.filter((p) => p.scope === 'project')
            .map((p) => (
              <label key={p.code}>
                <input
                  type="checkbox"
                  name="permission"
                  defaultChecked={selected.includes(p.code)}
                  value={p.code}
                />
                {p.code}
              </label>
            ))}
        </div>
      </fieldset>
    )
  }
  if (!permissions.data || permissions.error)
    return <Load query={permissions} />
  return (
    <>
      <section>
        <h2>Create project role</h2>
        <Form
          label="Create role"
          reset
          submit={(d) =>
            save({
              path: 'roles',
              method: 'POST',
              body: {
                code: field(d, 'code'),
                label: field(d, 'label'),
                permissions: d.getAll('permission'),
              },
            })
          }
        >
          <label>
            Code
            <input
              name="code"
              required
              pattern="[a-z][a-z0-9_]*"
              maxLength={48}
            />
          </label>
          <label>
            Label
            <input name="label" required maxLength={80} />
          </label>
          {choices()}
        </Form>
      </section>
      <section>
        <h2>Role grants</h2>
        <Load query={roles} />
        {error}
        {!roles.error &&
          roles.data?.map((r) => (
            <details key={r.id}>
              <summary>
                {r.label}{' '}
                <small>
                  {r.code} · {r.scope}
                </small>
              </summary>
              {r.scope === 'system' ? (
                <p>Reserved global access</p>
              ) : (
                <>
                  <Form
                    label="Rename"
                    submit={(d) =>
                      save({
                        path: 'roles/' + r.id,
                        method: 'PATCH',
                        body: Object.fromEntries(d),
                      })
                    }
                  >
                    <label>
                      Label
                      <input
                        name="label"
                        defaultValue={r.label}
                        maxLength={80}
                        required
                      />
                    </label>
                  </Form>
                  <Form
                    label="Save permissions"
                    submit={(d) =>
                      save({
                        path: 'roles/' + r.id + '/permissions',
                        method: 'PUT',
                        body: { permissions: d.getAll('permission') },
                      })
                    }
                  >
                    {choices(r.permissions ?? [])}
                  </Form>
                  {!r.builtIn && (
                    <Button
                      variant="danger"
                      disabled={busy}
                      onClick={() => {
                        if (confirm('Delete the unused role ' + r.label + '?'))
                          act({ path: 'roles/' + r.id, method: 'DELETE' })
                      }}
                    >
                      Delete unused role
                    </Button>
                  )}
                </>
              )}
            </details>
          ))}
      </section>
    </>
  )
}
export function Permissions({ actor }: Props) {
  const list = useList(actor, '/admin/permissions', permission)
  const { save } = useActions()
  return (
    <section>
      <h2>Permission catalog</h2>
      <p>Manage grants in Roles. System privileges are reserved.</p>
      <Load query={list} />
      {!list.error &&
        list.data?.map((p) => (
          <details key={p.id}>
            <summary>
              {p.code} <small>{p.scope}</small>
            </summary>
            {p.scope === 'system' ? (
              <p>{p.description}</p>
            ) : (
              <Form
                label="Update"
                submit={(d) =>
                  save({
                    path: 'permissions/' + p.id,
                    method: 'PATCH',
                    body: Object.fromEntries(d),
                  })
                }
              >
                <label>
                  Description
                  <input
                    name="description"
                    defaultValue={p.description}
                    required
                    maxLength={120}
                  />
                </label>
              </Form>
            )}
          </details>
        ))}
    </section>
  )
}

function Members({ actor, id }: Props & { id: string }) {
  const path = 'projects/' + id + '/members'
  const members = useList(actor, '/admin/' + path, membership)
  const users = useList(actor, '/admin/users', account)
  const roles = useList(actor, '/admin/roles', role)
  const { act, save, busy, error } = useActions()
  if (members.error || users.error || roles.error)
    return <Alert error={members.error ?? users.error ?? roles.error} />
  return (
    <>
      <h3>Project members</h3>
      <Load query={members} />
      <Load query={users} />
      <Load query={roles} />
      {error}
      <Form
        label="Assign role"
        submit={(d) =>
          save({
            path: path + '/' + field(d, 'user'),
            method: 'PUT',
            body: { roleId: field(d, 'role') },
          })
        }
      >
        <label>
          Account
          <select name="user" required>
            <option value="">Choose a user</option>
            {users.data
              ?.filter((u) => u.active && !u.admin)
              .map((u) => (
                <option key={u.id} value={u.id}>
                  {u.username}
                </option>
              ))}
          </select>
        </label>
        <label>
          Role
          <select name="role" required>
            <option value="">Choose a role</option>
            {roles.data
              ?.filter((r) => r.scope === 'project')
              .map((r) => (
                <option key={r.id} value={r.id}>
                  {r.label}
                </option>
              ))}
          </select>
        </label>
      </Form>
      {!members.error &&
        members.data?.map((m) => (
          <div className="row" key={m.userId}>
            <strong>{m.username}</strong>
            {m.label}
            <Button
              variant="quiet"
              disabled={busy}
              onClick={() =>
                act({ path: path + '/' + m.userId, method: 'DELETE' })
              }
            >
              Remove
            </Button>
          </div>
        ))}
      {members.data?.length === 0 && !members.error && (
        <small role="status">No assigned members</small>
      )}
    </>
  )
}
export function Projects({ actor }: Props) {
  const list = useList(actor, '/admin/projects', project)
  const [open, setOpen] = useState('')
  const { act, save, busy, error } = useActions()
  return (
    <>
      <section>
        <h2>Create project</h2>
        <Form
          label="Create project"
          reset
          submit={(d) =>
            save({
              path: 'projects',
              method: 'POST',
              body: Object.fromEntries(d),
            })
          }
        >
          <label>
            Project name
            <input name="name" required maxLength={100} />
          </label>
          <label>
            Slug
            <input
              name="slug"
              required
              pattern="[a-z0-9]+(-[a-z0-9]+)*"
              maxLength={64}
              placeholder="example-lab"
            />
          </label>
        </Form>
      </section>
      <section>
        <h2>Projects and membership</h2>
        <Load query={list} />
        {error}
        {!list.error &&
          list.data?.map((p) => (
            <details
              key={p.id}
              open={open === p.id}
              onToggle={(e) => {
                if (e.currentTarget.open) setOpen(p.id)
                else setOpen((v) => (v === p.id ? '' : v))
              }}
            >
              <summary>
                {p.name}{' '}
                <small>
                  {p.slug} · {p.archived ? 'Archived' : 'Active'}
                </small>
              </summary>
              {open === p.id && (
                <>
                  <Form
                    label="Rename project"
                    submit={(d) =>
                      save({
                        path: 'projects/' + p.id,
                        method: 'PATCH',
                        body: Object.fromEntries(d),
                      })
                    }
                  >
                    <label>
                      Project name
                      <input
                        name="name"
                        defaultValue={p.name}
                        required
                        maxLength={100}
                      />
                    </label>
                  </Form>
                  <Button
                    variant="quiet"
                    disabled={busy}
                    onClick={() =>
                      act({
                        path: 'projects/' + p.id,
                        method: 'PATCH',
                        body: { archived: !p.archived },
                      })
                    }
                  >
                    {p.archived ? 'Restore' : 'Archive'}
                  </Button>
                  <Members actor={actor} id={p.id} />
                </>
              )}
            </details>
          ))}
      </section>
    </>
  )
}
export function Audit({ actor }: Props) {
  const [offset, setOffset] = useState(0)
  const { query: events, pageSize, maxOffset } = useAuditPage(actor, offset)
  return (
    <section>
      <h2>Recent activity</h2>
      <div className="row">
        <Button disabled={!offset} onClick={() => setOffset(offset - pageSize)}>
          Previous
        </Button>
        <span role="status">Page {offset / pageSize + 1}</span>
        <Button
          disabled={!!events.error || events.data?.length !== pageSize || offset >= maxOffset}
          onClick={() => setOffset(offset + pageSize)}
        >
          Next
        </Button>
      </div>
      <Load query={events} />
      {!events.error && events.data?.length === 0 && <p>No events on this page.</p>}
      {!events.error &&
        events.data?.map((a) => (
          <div className="row" key={a.id}>
            <strong>{a.action}</strong>
            {a.outcome}
            <small>{new Date(a.created_at).toLocaleString()}</small>
          </div>
        ))}
    </section>
  )
}
