import { defineStore } from 'pinia'

// 记录动态路由是否已生成，避免重复注册
export const usePermissionStore = defineStore('permission', {
  state: () => ({
    routesLoaded: false,
    dynamicRoutes: []
  }),
  actions: {
    setLoaded(routes) {
      this.routesLoaded = true
      this.dynamicRoutes = routes
    },
    reset() {
      this.routesLoaded = false
      this.dynamicRoutes = []
    }
  }
})
