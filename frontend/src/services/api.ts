/**
 * API & SSE Service
 * Phase: 0 — Health check + SSE test-events + Hermes echo
 */

const API_BASE = import.meta.env.VITE_API_BASE || ''

export interface HealthResponse {
  status: string
  redis: string
  hermes: {
    status: string
    detail?: unknown
    error?: string
  }
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/v1/agent/recruit/health`)
  if (!res.ok) throw new Error(`Health check failed: ${res.status}`)
  return res.json()
}

export async function fetchHermesEcho(message: string = 'Hello from AI4TALENTS'): Promise<Record<string, unknown>> {
  const res = await fetch(`${API_BASE}/api/v1/agent/recruit/hermes-echo`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  })
  if (!res.ok) throw new Error(`Hermes echo failed: ${res.status}`)
  return res.json()
}

export interface SSEMessage {
  type: string
  task_id: string | null
  data: Record<string, unknown>
  message: string
  timestamp: string
}

export function connectSSE(
  onMessage: (msg: SSEMessage) => void,
  onError?: (err: Error) => void,
  onClose?: () => void,
): () => void {
  const url = `${API_BASE}/api/v1/agent/recruit/test-events`
  const source = new EventSource(url)

  source.onmessage = (event) => {
    try {
      const parsed: SSEMessage = JSON.parse(event.data)
      onMessage(parsed)
    } catch (e) {
      console.error('Failed to parse SSE message:', event.data)
    }
  }

  source.onerror = (err) => {
    console.error('SSE error:', err)
    if (onError) onError(new Error('SSE connection error'))
    source.close()
  }

  source.onopen = () => {
    console.log('SSE connection opened')
  }

  return () => {
    source.close()
    if (onClose) onClose()
  }
}
