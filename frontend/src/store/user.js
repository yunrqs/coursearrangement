import { defineStore } from 'pinia'
import { getToken, setToken, setUser, getUser, clearAuth } from '@/utils/auth'
import * as authApi from '@/api/auth'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: getToken() || '',
    userInfo: getUser() || null,
    roles: [],
    permissions: [],
    menus: []
  }),
  getters: {
    isLoggedIn: (state) => !!state.token,
    username: (state) => state.userInfo?.username || state.userInfo?.realName || state.userInfo?.name || '',
    // 后端返回角色编码（admin/teacher/student），mock 返回角色对象
    roleCodes: (state) => (state.roles || []).map((r) => (typeof r === 'string' ? r : r.code || ''))
  },
  actions: {
    async login(payload) {
      const data = await authApi.login(payload)
      this.token = data.accessToken
      setToken(data.accessToken)
      // 登录后拉取完整用户信息 + 权限 + 菜单
      await this.fetchUserInfo()
      return data
    },
    async fetchUserInfo() {
      const data = await authApi.me()
      this.userInfo = data.user || data
      this.roles = data.roles || []
      this.permissions = data.permissions || []
      this.menus = data.menus || []
      setUser(this.userInfo)
      return data
    },
    hasPermission(perm) {
      if (!perm) return true
      return this.permissions.includes(perm)
    },
    // 按钮级判断：管理员放行，其余按功能点判断
    can(perm) {
      if (!perm) return true
      if (this.roleCodes.includes('admin')) return true
      return this.hasPermission(perm)
    },
    async logout() {
      try {
        await authApi.logout()
      } catch (e) {
        // 忽略登出接口异常
      }
      this.reset()
    },
    reset() {
      this.token = ''
      this.userInfo = null
      this.roles = []
      this.permissions = []
      this.menus = []
      clearAuth()
    }
  }
})
