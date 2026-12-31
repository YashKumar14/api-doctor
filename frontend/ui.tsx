import {
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
  type ButtonHTMLAttributes,
} from 'react'
import { Failure } from './api'

export function Button({
  children,
  variant = 'solid',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'solid' | 'quiet' | 'danger'
}) {
  return (
    <button className={'button ' + variant} {...props}>
      {children}
    </button>
  )
}
export function Alert({ error }: { error: unknown }) {
  if (!error) return null
  return (
    <p role="alert">
      {error instanceof Failure
        ? error.message
        : 'Unable to complete the request. Check the local service.'}
    </p>
  )
}
export function Form({
  children,
  submit,
  label,
  disabled = false,
  reset = false,
}: {
  children: ReactNode
  submit: (data: FormData) => Promise<unknown>
  label: string
  disabled?: boolean
  reset?: boolean
}) {
  const lock = useRef(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>()
  const [done, setDone] = useState(false)
  async function handle(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (lock.current || disabled) return
    lock.current = true
    const element = e.currentTarget
    const values = new FormData(element)
    setBusy(true)
    setError(null)
    setDone(false)
    try {
      await submit(values)
      if (reset) element.reset()
      setDone(true)
    } catch (err) {
      setError(err)
    } finally {
      lock.current = false
      setBusy(false)
    }
  }
  return (
    <form onSubmit={handle} onChange={() => setDone(false)}>
      {children}
      <Button disabled={busy || disabled}>{busy ? 'Working…' : label}</Button>
      <Alert error={error} />
      {done && <small role="status">Saved</small>}
    </form>
  )
}
export function Password({ current = false }: { current?: boolean }) {
  return (
    <label>
      {current ? 'Current password' : 'New password'}
      <input
        name={current ? 'current' : 'password'}
        type="password"
        minLength={current ? 1 : 15}
        maxLength={128}
        autoComplete={current ? 'current-password' : 'new-password'}
        required
      />
      {!current && <small>15–128 characters</small>}
    </label>
  )
}
export function Load({
  query,
}: {
  query: {
    isPending: boolean
    error: Error | null
    refetch: () => Promise<unknown>
  }
}) {
  if (query.error)
    return (
      <>
        <Alert error={query.error} />
        <Button variant="quiet" onClick={() => void query.refetch()}>
          Retry
        </Button>
      </>
    )
  return query.isPending ? <p role="status">Loading…</p> : null
}
export const field = (data: FormData, key: string) =>
  String(data.get(key) ?? '')
export function Brand() {
  return (
    <div className="brand">
      <span aria-hidden>✚</span> API Doctor
    </div>
  )
}
