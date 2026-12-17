// Every call to the calculator's API. In team mode the sign-in token is kept for this browser tab only.
const TOKEN_KEY = 'calculator-token'

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

export function savedToken(): string | null {
  try {
    return sessionStorage.getItem(TOKEN_KEY)
  }
  catch {
    return null
  }
}

export function saveToken(token: string | null) {
  try {
    if (token)
      sessionStorage.setItem(TOKEN_KEY, token)
    else
      sessionStorage.removeItem(TOKEN_KEY)
  }
  catch {
    // Storage can be blocked; the user then signs in again after a reload.
  }
}

// A sign-in that ran out, or that an Admin ended, answers 401: the token is dropped and the page shows sign-in again.
let signedOut: (() => void) | null = null
export function whenSignedOut(handler: () => void) {
  signedOut = handler
}

function endedSignIn(status: number) {
  if (status === 401 && savedToken()) {
    saveToken(null)
    signedOut?.()
  }
}

function headers(json: boolean): Record<string, string> {
  const out: Record<string, string> = {}
  const token = savedToken()
  if (token)
    out.Authorization = `Bearer ${token}`
  if (json)
    out['Content-Type'] = 'application/json'
  return out
}

// FastAPI sends a refusal as { detail: "..." }, or as a list of field problems when a value has the wrong shape.
function messageOf(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string')
    return detail
  if (Array.isArray(detail))
    return detail.map(d => `${(d.loc ?? []).slice(1).join('.')}: ${d.msg}`).join('; ')
  return `HTTP ${status}`
}

export async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: headers(body !== undefined),
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (response.status === 204)
    return undefined as T
  let parsed: unknown = null
  try {
    parsed = await response.json()
  }
  catch {
    // Not JSON: the message falls back to the status.
  }
  if (!response.ok) {
    endedSignIn(response.status)
    throw new ApiError(response.status, messageOf(parsed, response.status))
  }
  return parsed as T
}

// Exports come back as files. The browser saves them under the name the server gives.
export async function download(path: string) {
  const response = await fetch(`/api${path}`, { headers: headers(false) })
  if (!response.ok) {
    let parsed: unknown = null
    try {
      parsed = await response.json()
    }
    catch {}
    endedSignIn(response.status)
    throw new ApiError(response.status, messageOf(parsed, response.status))
  }
  const blob = await response.blob()
  const disposition = response.headers.get('Content-Disposition') ?? ''
  const name = /filename="?([^";]+)"?/.exec(disposition)?.[1] ?? 'export'
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = name
  document.body.append(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

// A file read as base64, without the "data:...;base64," prefix the browser puts in front.
export function readAsBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result).replace(/^data:[^,]*,/, ''))
    reader.onerror = () => reject(reader.error)
    reader.readAsDataURL(file)
  })
}
