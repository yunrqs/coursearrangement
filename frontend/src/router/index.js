import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/schedule' },
  { path: '/courses', component: () => import('./views/CourseView.vue') },
  { path: '/teachers', component: () => import('./views/TeacherView.vue') },
  { path: '/classes', component: () => import('./views/ClassView.vue') },
  { path: '/classrooms', component: () => import('./views/ClassroomView.vue') },
  { path: '/schedule', component: () => import('./views/ScheduleView.vue') }
]

export default createRouter({
  history: createWebHistory(),
  routes
})