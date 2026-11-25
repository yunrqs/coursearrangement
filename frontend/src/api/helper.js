import request from '@/utils/request'

// 通用 CRUD 工厂，用于主数据资源（校区/学院/学段/年级/班级/教师/教室/课程等）
export function crud(resource) {
  return {
    list: (params) => request.get(`/${resource}`, { params }),
    get: (id) => request.get(`/${resource}/${id}`),
    create: (data) => request.post(`/${resource}`, data),
    update: (id, data) => request.put(`/${resource}/${id}`, data),
    remove: (id) => request.delete(`/${resource}/${id}`)
  }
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
