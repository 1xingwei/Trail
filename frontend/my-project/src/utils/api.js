export const API = '/api'

export function authHeaders() {
  const h = { 'Content-Type': 'application/json' }
  const token = localStorage.getItem('trippal_token') || ''
  if (token) h['Authorization'] = 'Bearer ' + token
  return h
}

/** 解析后端错误信息 */
export async function parseError(res) {
  if (res.status === 401) return '登录已失效，请重新登录'
  const text = await res.text()
  try {
    const json = JSON.parse(text)
    return json.detail || json.message || text
  } catch (_) {
    return text || '请求失败'
  }
}

/** 友好错误信息 */
export function friendlyError(msg) {
  if (!msg) return '抱歉，服务暂不可用，请稍后重试'
  if (msg.includes('{') && msg.includes('}')) {
    try {
      const parsed = JSON.parse(msg)
      return '抱歉，请求遇到问题：' + (parsed.detail || parsed.message || '请稍后重试')
    } catch (_) {}
  }
  return '抱歉，' + msg
}
