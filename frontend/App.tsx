import {useEffect, useState} from 'react'

type Seed = {enabled: boolean, revisionId: string}
type Run = {status: number | null, elapsedMs: number, safeBody?: object, error?: string}

export default function App() {
  const [seed, setSeed] = useState<Seed>()
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<Run>()
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/v1/seed').then(async response => {
      if (!response.ok) throw Error()
      setSeed(await response.json())
    }).catch(() => setError('Cannot reach the local API. Reload to retry.'))
  }, [])

  async function send() {
    if (seed?.enabled !== true || busy) return
    setBusy(true)
    setResult(undefined)
    setError('')
    try {
      const response = await fetch('/api/v1/runs', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({revisionId: seed.revisionId, variant: 'normal'})
      })
      if (!response.ok) throw Error()
      const run: Run = await response.json()
      setResult(run)
      if (run.error) setSeed({...seed, enabled: false})
    } catch {
      setSeed({...seed, enabled: false})
      setError('Request unavailable. Check the local workers and reload.')
    } finally { setBusy(false) }
  }

  return <main className="mx-auto max-w-3xl px-5 py-12">
    <header className="flex items-center gap-3 text-xl font-bold">
      <span aria-hidden className="rounded-xl bg-teal-800 px-3 py-1 text-white">+</span>
      API Doctor
    </header>
    <p className="mt-14 text-xs font-bold uppercase tracking-widest text-teal-800">Synthetic fixture</p>
    <h1 className="mt-2 text-3xl font-semibold tracking-tight">Request lab</h1>
    <section className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-center gap-4">
        <strong className="rounded bg-teal-50 px-3 py-1 text-teal-900">GET</strong>
        <code className="grow">/items/1</code>
        <button disabled={seed?.enabled !== true || busy} onClick={send}
          className="rounded-lg bg-teal-800 px-7 py-2 font-semibold text-white disabled:bg-slate-500">
          {busy ? 'Sending…' : 'Send'}
        </button>
      </div>
      <p role="status" className="mt-5 text-sm text-slate-700">
        {error || (!seed ? 'Checking isolation…' : seed.enabled ? 'Local workers verified'
          : 'Send locked. Verify worker isolation on Docker Desktop for Windows, then reload.')}
      </p>
      <hr className="my-6 border-slate-200"/>
      <h2 className="font-semibold">Response</h2>
      <div aria-live="polite">
        <p className="my-3 text-sm">Local fixture execution + IPC · {result ? result.elapsedMs.toFixed(2) + ' ms' : '—'}</p>
        <pre className="min-h-36 rounded-xl bg-slate-900 p-5 text-sm text-teal-100">
          {result ? result.error || 'HTTP ' + result.status + '\n' + JSON.stringify(result.safeBody,null,2) : 'No response yet'}
        </pre>
      </div>
    </section>
  </main>
}
