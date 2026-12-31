import { useEffect, useState } from 'react'

const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '')

export async function api(path, { params, body } = {}) {
  const query = params ? '?' + new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null)) : ''
  const res = await fetch(BASE + path + query, body
    ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
    : undefined)
  if (!res.ok) {
    const detail = (await res.json().catch(() => ({}))).detail
    throw new Error(Array.isArray(detail) ? detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join('; ') : detail || `Request failed (${res.status})`)
  }
  return res.json()
}

/** Fetch on mount and whenever params change; stale responses are ignored. */
export function useApi(path, params) {
  const [state, setState] = useState({ data: null, error: null })
  const key = JSON.stringify(params || {})
  useEffect(() => {
    let current = true
    api(path, { params: JSON.parse(key) })
      .then((data) => current && setState({ data, error: null }))
      .catch((e) => current && setState({ data: null, error: e.message }))
    return () => { current = false }
  }, [path, key])
  return state
}
