export function formatTime(ts) {
  const d = new Date(ts), now = new Date(), diff = now - d
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return Math.floor(diff / 60000) + '分钟前'
  if (diff < 86400000) return Math.floor(diff / 3600000) + '小时前'
  return [d.getMonth()+1, d.getDate()].join('/') + ' ' + [d.getHours(), d.getMinutes()].map(n=>String(n).padStart(2,'0')).join(':')
}

export function isWarningMsg(content) {
  if (!content) return false
  return /搜索失败|搜索.*超时|搜索.*不可用|搜索遇到问题|请求失败|请求超时|服务暂不可用|timed\s*out/i.test(content)
}
