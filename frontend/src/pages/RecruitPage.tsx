/**
 * Recruit Page
 * Phase: 0 — Displays health status, Hermes connectivity, SSE test, and Agent chat dialog
 */

import { useEffect, useState } from 'react'
import ChatDialog from '../components/ChatDialog'
import { connectSSE, fetchHealth, fetchHermesEcho, type HealthResponse, type SSEMessage } from '../services/api'

export default function RecruitPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [healthError, setHealthError] = useState('')
  const [messages, setMessages] = useState<SSEMessage[]>([])
  const [sseConnected, setSseConnected] = useState(false)
  const [hermesEchoResult, setHermesEchoResult] = useState<Record<string, unknown> | null>(null)
  const [hermesEchoLoading, setHermesEchoLoading] = useState(false)

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch((err) => setHealthError(err.message))
  }, [])

  useEffect(() => {
    const cleanup = connectSSE(
      (msg) => setMessages((prev) => [...prev, msg]),
      () => setSseConnected(false),
      () => setSseConnected(false),
    )
    setSseConnected(true)
    return cleanup
  }, [])

  const handleHermesEcho = async () => {
    setHermesEchoLoading(true)
    try {
      const res = await fetchHermesEcho()
      setHermesEchoResult(res)
    } catch (err: any) {
      setHermesEchoResult({ status: 'error', detail: err.message })
    } finally {
      setHermesEchoLoading(false)
    }
  }

  return (
    <div>
      {/* Health Status */}
      <section style={{ marginBottom: 24, padding: 16, border: '1px solid #ddd', borderRadius: 8 }}>
        <h2>🔌 后端状态</h2>
        {health ? (
          <div>
            <p>Status: <strong>{health.status}</strong></p>
            <p>Redis: <strong>{health.redis}</strong></p>
            <p>Hermes API Server: <strong style={{ color: health.hermes.status === 'ok' ? 'green' : 'orange' }}>{health.hermes.status}</strong></p>
          </div>
        ) : healthError ? (
          <p style={{ color: 'red' }}>Error: {healthError}</p>
        ) : (
          <p>Loading...</p>
        )}
      </section>

      {/* Hermes Echo Test */}
      <section style={{ marginBottom: 24, padding: 16, border: '1px solid #ddd', borderRadius: 8 }}>
        <h2>🤖 Hermes 连通性测试</h2>
        <button onClick={handleHermesEcho} disabled={hermesEchoLoading} style={{ padding: '8px 16px', cursor: 'pointer' }}>
          {hermesEchoLoading ? 'Sending...' : '发送 Echo 请求'}
        </button>
        {hermesEchoResult && (
          <pre style={{ marginTop: 12, background: '#f5f5f5', padding: 12, borderRadius: 4, fontSize: 12 }}>
            {JSON.stringify(hermesEchoResult, null, 2)}
          </pre>
        )}
      </section>

      {/* Agent Chat Dialog */}
      <section style={{ marginBottom: 24 }}>
        <ChatDialog />
      </section>

      {/* SSE Stream */}
      <section style={{ padding: 16, border: '1px solid #ddd', borderRadius: 8 }}>
        <h2>📡 SSE 实时消息</h2>
        <p>Connection: {sseConnected ? '🟢 Connected' : '🔴 Disconnected'}</p>
        <div style={{ marginTop: 12, maxHeight: 300, overflowY: 'auto', background: '#f5f5f5', padding: 12, borderRadius: 4 }}>
          {messages.length === 0 ? (
            <p style={{ color: '#888' }}>Waiting for messages...</p>
          ) : (
            messages.map((msg, idx) => (
              <div key={idx} style={{ marginBottom: 8, fontFamily: 'monospace', fontSize: 13 }}>
                <span style={{ color: '#666' }}>[{msg.type}]</span>{' '}
                <span>{msg.message}</span>
                {msg.data && Object.keys(msg.data).length > 0 && (
                  <pre style={{ margin: '4px 0 0', fontSize: 12 }}>{JSON.stringify(msg.data, null, 2)}</pre>
                )}
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  )
}
