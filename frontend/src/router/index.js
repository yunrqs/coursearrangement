import { createRouter, createWebHistory } from 'vue-router'
import Layout from '@/layout/index.vue'
import { useUserStore } from '@/store/user'
import { usePermissionStore } from '@/store/permission'

// 常量路由
export const constantRoutes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login/index.vue'),
    meta: { title: '登录', hidden: true }
  },
  {
    path: '/',
    name: 'Layout',
    component: Layout,
    children: []
  },
  {
    path: '/404',
    name: 'NotFound',
    component: () => import('@/views/error/404.vue'),
    meta: { title: '404', hidden: true }
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/404',
    meta: { hidden: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes: constantRoutes,
  scrollBehavior: () => ({ top: 0 })
})

// 视图组件映射：后端菜单返回 component 字符串（如 system/user/index）
const modules = import.meta.glob('../views/**/*.vue')

export function resolveComponent(component) {
  if (!component) return null
  const key = `../views/${component}.vue`
  return modules[key] || null
}

// 将菜单树扁平化为可注册的叶子路由
// 菜单 type：1 目录 2 菜单 3 按钮/权限；目录仅用于侧边栏分组，不注册路由
export function menusToRoutes(menus) {
  const routes = []
  const walk = (items) => {
    for (const m of items || []) {
      if (m.type === 2 && m.component) {
        // 子路由相对父路由(Layout '/')注册，path 不能以 '/' 开头
        routes.push({
          path: (m.path || '').replace(/^\//, ''),
          name: m.path.replace(/\//g, '_'),
          component: resolveComponent(m.component),
          meta: { title: m.name, icon: m.icon, permission: m.permission || '' }
        })
      }
      if (m.children && m.children.length) walk(m.children)
    }
  }
  walk(menus)
  return routes
}

// 第一个可访问的叶子菜单路径，作为登录后默认首页
export function firstMenuPath(menus) {
  for (const m of menus || []) {
    if (m.type === 2 && m.path) return m.path
    if (m.children && m.children.length) {
      const p = firstMenuPath(m.children)
      if (p) return p
    }
  }
  return ''
}

// 权限路由守卫：登录态 + 按菜单动态注册路由
const WHITE_LIST = ['/login', '/404']

router.beforeEach(async (to, from, next) => {
  const userStore = useUserStore()
  const permStore = usePermissionStore()

  if (userStore.isLoggedIn) {
    if (to.path === '/login') {
      return next({ path: '/' })
    }
    if (!permStore.routesLoaded) {
      try {
        await userStore.fetchUserInfo()
        const routes = menusToRoutes(userStore.menus)
        routes.forEach((r) => router.addRoute('Layout', r))
        permStore.setLoaded(routes)
        // 刷新时目标路径会先被兜底规则重定向到 /404，这里回到用户原本访问的地址
        const target = to.redirectedFrom ? to.redirectedFrom.fullPath : to.fullPath
        return next({ path: target, replace: true })
      } catch (e) {
        userStore.reset()
        permStore.reset()
        return next(`/login?redirect=${to.fullPath}`)
      }
    }
    if (to.path === '/') {
      return next({ path: firstMenuPath(userStore.menus) || '/404', replace: true })
    }
    return next()
  }

  if (WHITE_LIST.includes(to.path)) return next()
  return next(`/login?redirect=${to.fullPath}`)
})

export default router
