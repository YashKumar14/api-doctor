// @vitest-environment jsdom
import {expect, test, vi} from 'vitest'
import {render, screen, fireEvent, cleanup} from '@testing-library/react'
import App from './App'

test.each([false,true])('Send follows readiness %s', async enabled => {
  const fetch = vi.fn()
    .mockResolvedValueOnce(Response.json({enabled,revisionId:'seed'}))
    .mockResolvedValueOnce(Response.json({status:200, elapsedMs:3, safeBody:{id:1}}))
  vi.stubGlobal('fetch', fetch)
  render(<App/>)
  const button = screen.getByRole('button') as HTMLButtonElement
  expect(button.disabled).toBe(true)
  await screen.findByText(enabled ? /workers verified/ : /Send locked/)
  fireEvent.click(button)
  expect(fetch).toHaveBeenCalledTimes(enabled ? 2 : 1)
  if (enabled) {
    await screen.findByText(/HTTP 200/)
    screen.getByText(/Local fixture execution \+ IPC · 3.00 ms/)
  }
  cleanup()
  vi.unstubAllGlobals()
})
