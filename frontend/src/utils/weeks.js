// 周次解析：后端 weeks 形如 "1-13,15-17"、"14"、"7-9单"；空表示每周都上

export function weekSetOf(raw) {
  const text = (raw || '').trim()
  if (!text) return null // null 表示全部周
  const set = new Set()
  for (const part of text.split(/[,，]/)) {
    const m = part.trim().match(/^(\d+)(?:-(\d+))?(单|双)?$/)
    if (!m) continue
    const from = Number(m[1])
    const to = m[2] ? Number(m[2]) : from
    const parity = m[3]
    for (let w = from; w <= to; w++) {
      if (parity === '单' && w % 2 === 0) continue
      if (parity === '双' && w % 2 === 1) continue
      set.add(w)
    }
  }
  return set.size ? set : null
}

export function isActiveInWeek(item, week) {
  if (!week) return true
  const set = weekSetOf(item?.weeks)
  return set === null || set.has(week)
}

export function maxWeekOf(items) {
  let max = 0
  for (const item of items || []) {
    const set = weekSetOf(item?.weeks)
    if (!set) continue
    for (const w of set) if (w > max) max = w
  }
  return max
}
