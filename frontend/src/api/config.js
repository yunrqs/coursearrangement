import request from '@/utils/request'

// 系统配置（FR-7.3/7.4）：排课规则 + 功能开关
export const configApi = {
  get: () => request.get('/config'),
  save: (data) => request.put('/config', data)
}
