import request from '@/utils/request'
import { crud } from './helper'

// 用户管理（FR-1）
export const userApi = {
  ...crud('users'),
  updateStatus: (id, status) => request.put(`/users/${id}/status`, { status }),
  resetPassword: (id, password) => request.put(`/users/${id}/password`, { password }),
  assignRoles: (id, roleIds) => request.put(`/users/${id}/roles`, { roleIds })
}

// 角色管理（FR-1）
export const roleApi = {
  ...crud('roles'),
  assign: (id, data) => request.put(`/roles/${id}/permissions`, data)
}

// 权限管理（FR-1）
export const permissionApi = crud('permissions')

// 菜单管理（FR-1）
export const menuApi = crud('menus')
