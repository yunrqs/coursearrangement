import request from '@/utils/request'

// 通用 CRUD 工厂，用于主数据资源（校区/学院/学段/年级/班级/教师/教室/课程等）
export function crud(resource) {
  return {
    list: (params) => request.get(`/${resource}`, { params }),
    get: (id) => request.get(`/${resource}/${id}`),
    create: (data) => request.post(`/${resource}`, data),
    update: (id, data) => request.put(`/${resource}/${id}`, data),
    remove: (id, params) => request.delete(`/${resource}/${id}`, { params })
  }
}

// 后端列表接口统一返回裸数组，mock 可能返回 { list, total }，这里归一化为数组
export function toList(data) {
  if (Array.isArray(data)) return data
  if (data && Array.isArray(data.list)) return data.list
  return []
}

// 平铺列表转树（菜单用），后端 /menus 返回扁平结构
export function buildTree(list, parentId = 0, idKey = 'id', parentKey = 'parentId') {
  const nodes = (list || []).map((x) => ({ ...x, children: [] }))
  const byId = new Map(nodes.map((n) => [n[idKey], n]))
  const roots = []
  nodes.forEach((n) => {
    const parent = byId.get(n[parentKey])
    if (parent) parent.children.push(n)
    else if (!n[parentKey] || n[parentKey] === parentId) roots.push(n)
    else roots.push(n)
  })
  return roots
}

// 下载文件（Blob）
export async function download(url, params, filename) {
  const res = await request.get(url, { params, responseType: 'blob' })
  const blob = new Blob([res])
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = filename
  link.click()
  URL.revokeObjectURL(link.href)
}
