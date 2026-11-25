<template>
  <template v-for="item in menus" :key="item.id">
    <!-- 有可见子节点 => 子菜单；否则 => 菜单项 -->
    <el-sub-menu v-if="hasChildren(item)" :index="item.path">
      <template #title>
        <el-icon v-if="item.icon"><component :is="item.icon" /></el-icon>
        <span>{{ item.name }}</span>
      </template>
      <SidebarItem :menus="item.children" />
    </el-sub-menu>

    <el-menu-item v-else :index="item.path">
      <el-icon v-if="item.icon"><component :is="item.icon" /></el-icon>
      <template #title>{{ item.name }}</template>
    </el-menu-item>
  </template>
</template>

<script setup>
defineProps({
  menus: { type: Array, default: () => [] }
})

// 过滤按钮/权限节点后判断是否存在可展示子节点
function hasChildren(item) {
  const children = (item.children || []).filter((c) => c.type !== 3)
  return children.length > 0
}
</script>
