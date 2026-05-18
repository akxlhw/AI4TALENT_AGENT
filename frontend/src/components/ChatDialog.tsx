/**
 * ChatDialog — Agent 对话演示框
 * Phase: 0 Extension — Streaming chat with Hermes via POST SSE
 */

import { useCallback, useRef, useState } from 'react'

interface ChatMessage {
  role: 'user' | 'agent'
  content: string
}

export default function ChatDialog() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const abortRef = useRef<AbortController | null>(null)

  const handleSend = useCallback(async () => {
    if (!input.trim() || loading) return

    const userMsg = input.trim()
    setInput('')
    setMessages((prev) => [...prev, { role: 'user', content: userMsg }])
    setLoading(true)

    // Add placeholder for agent response
    setMessages((prev) => [...prev, { role: 'agent', content: '' }])

    const abort = new AbortController()
    abortRef.current = abort

    try {
      const form = new FormData()
      form.append('message', userMsg)

      const res = await fetch('/api/v1/agent/chat/stream', {
        method: 'POST',
        body: form,
        signal: abort.signal,
      })

      if (!res.ok || !res.body) {
        throw new Error(`HTTP ${res.status}`)
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const data = line.slice(6)
          if (data === '[DONE]') continue

          try {
            const parsed = JSON.parse(data)
            if (parsed.type === 'delta') {
              setMessages((prev) => {
                const last = prev[prev.length - 1]
                if (last?.role !== 'agent') return prev
                return [...prev.slice(0, -1), { ...last, content: last.content + parsed.content }]
              })
            } else if (parsed.type === 'done') {
              setLoading(false)
            } else if (parsed.type === 'error') {
              setMessages((prev) => {
                const last = prev[prev.length - 1]
                if (last?.role !== 'agent') return prev
                return [...prev.slice(0, -1), { ...last, content: `⚠️ 错误：${parsed.message}` }]
              })
              setLoading(false)
            }
          } catch {
            // ignore parse errors
          }
        }
      }
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        setMessages((prev) => {
          const next = [...prev]
          const last = next[next.length - 1]
          if (last.role === 'agent') {
            last.content = `⚠️ 请求失败：${err.message}`
          }
          return next
        })
      }
      setLoading(false)
    }
  }, [input, loading])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <section
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: 480,
        border: '1px solid #ddd',
        borderRadius: 8,
        overflow: 'hidden',
      }}
    >
      {/* Header */}
      <div
        style={{
          padding: '12px 16px',
          background: '#f8f9fa',
          borderBottom: '1px solid #ddd',
          fontWeight: 600,
        }}
      >
        🤖 Agent 对话演示
      </div>

      {/* Messages */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: 16,
          display: 'flex',
          flexDirection: 'column',
          gap: 12,
        }}
      >
        {messages.length === 0 && (
          <p style={{ color: '#888', textAlign: 'center', marginTop: 40 }}>
            输入消息，与 Hermes Agent 对话...
          </p>
        )}
        {messages.map((msg, idx) => (
          <div
            key={idx}
            style={{
              alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
              maxWidth: '80%',
              padding: '10px 14px',
              borderRadius: 12,
              background: msg.role === 'user' ? '#007bff' : '#f1f3f4',
              color: msg.role === 'user' ? '#fff' : '#333',
              fontSize: 14,
              lineHeight: 1.5,
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-word',
            }}
          >
            {msg.content || (msg.role === 'agent' && loading ? '思考中...' : '')}
          </div>
        ))}
      </div>

      {/* Input */}
      <div
        style={{
          display: 'flex',
          gap: 8,
          padding: 12,
          borderTop: '1px solid #ddd',
          background: '#fff',
        }}
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="输入消息，按 Enter 发送..."
          disabled={loading}
          style={{
            flex: 1,
            padding: '8px 12px',
            border: '1px solid #ccc',
            borderRadius: 6,
            fontSize: 14,
            outline: 'none',
          }}
        />
        <button
          onClick={handleSend}
          disabled={loading || !input.trim()}
          style={{
            padding: '8px 16px',
            background: loading ? '#ccc' : '#007bff',
            color: '#fff',
            border: 'none',
            borderRadius: 6,
            cursor: loading ? 'not-allowed' : 'pointer',
            fontSize: 14,
          }}
        >
          {loading ? '发送中...' : '发送'}
        </button>
      </div>
    </section>
  )
}
