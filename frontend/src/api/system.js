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
  getPermissions: (id) => request.get(`/roles/${id}/permissions`),
  assignPermissions: (id, permissionIds) => request.put(`/roles/${id}/permissions`, { permissionIds }),
  getMenus: (id) => request.get(`/roles/${id}/menus`),
  assignMenus: (id, menuIds) => request.put(`/roles/${id}/menus`, { menuIds })
}

// 权限管理（FR-1）
export const permissionApi = crud('permissions')

// 菜单管理（FR-1）
export const menuApi = crud('menus')
