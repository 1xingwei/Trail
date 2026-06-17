const BASE = 'http://localhost:8080/api'

async function request(method, path, body) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
  }
  if (body) opts.body = JSON.stringify(body)
  const res = await fetch(BASE + path, opts)
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }))
    throw new Error(err.error || res.statusText)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  get:    (path)           => request('GET', path),
  post:   (path, body)     => request('POST', path, body),
  delete: (path)           => request('DELETE', path),

  /** SSE streaming for chat messages */
  sendMessageStream(convId, content, onEvent) {
    return fetch(BASE + `/conversations/${convId}/messages`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content }),
    }).then(async (res) => {
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const event = JSON.parse(line.slice(6))
              onEvent(event)
            } catch (e) { /* skip malformed */ }
          }
        }
      }
    })
  },

  /** Upload document for RAG */
  uploadDocument(file) {
    const form = new FormData()
    form.append('file', file)
    return fetch(BASE + '/rag/documents', { method: 'POST', body: form })
      .then(r => r.json())
  }
}
