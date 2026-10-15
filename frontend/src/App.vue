<template>
  <el-container class="layout">
    <el-aside width="200px" class="aside">
      <h2 class="logo">课程排课系统</h2>
      <el-menu :default-active="$route.path" router>
        <el-menu-item index="/courses">课程管理</el-menu-item>
        <el-menu-item index="/teachers">教师管理</el-menu-item>
        <el-menu-item index="/classes">班级管理</el-menu-item>
        <el-menu-item index="/classrooms">教室管理</el-menu-item>
        <el-menu-item index="/schedule">排课与课表</el-menu-item>
      </el-menu>
    </el-aside>
    <el-main>
      <router-view />
    </el-main>
  </el-container>
</template>

<style>
.layout {
  height: 100vh;
}
.aside {
  background: #001529;
}
.logo {
  color: #fff;
  text-align: center;
  padding: 16px 0;
  font-size: 16px;
}
</style>