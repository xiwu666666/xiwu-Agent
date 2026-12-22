<template>
  <div class="app-layout">
    <el-container class="app-container">
      <el-aside width="220px" class="app-aside">
        <div class="brand">
          <img class="brand__logo" src="@/assets/imgs/logo.png" alt="" />
          <span class="brand__name">校园课程智能助手</span>
        </div>
        <el-menu
          :default-active="activeMenu"
          router
          class="app-menu"
        >
          <el-menu-item index="/manager/home">
            <el-icon><HomeFilled /></el-icon>
            <span>系统首页</span>
          </el-menu-item>
          <el-menu-item index="/manager/chat">
            <el-icon><ChatDotRound /></el-icon>
            <span>课程助手</span>
          </el-menu-item>

          <template v-if="userInfo?.role !== 'admin'">
            <el-menu-item index="/manager/schedule">
              <el-icon><Calendar /></el-icon>
              <span>我的课表</span>
            </el-menu-item>
            <el-menu-item index="/manager/assignment">
              <el-icon><Tickets /></el-icon>
              <span>作业 / DDL</span>
            </el-menu-item>
            <el-menu-item index="/manager/score">
              <el-icon><DataLine /></el-icon>
              <span>成绩绩点</span>
            </el-menu-item>
            <el-menu-item index="/manager/flashcard">
              <el-icon><Collection /></el-icon>
              <span>复习卡片</span>
            </el-menu-item>
            <el-menu-item index="/manager/study-plan">
              <el-icon><Notebook /></el-icon>
              <span>学习计划</span>
            </el-menu-item>
            <el-menu-item index="/manager/dashboard">
              <el-icon><DataAnalysis /></el-icon>
              <span>学习数据</span>
            </el-menu-item>
          </template>

          <template v-if="userInfo?.role === 'admin'">
            <el-menu-item index="/manager/course">
              <el-icon><Reading /></el-icon>
              <span>课程管理</span>
            </el-menu-item>
            <el-menu-item index="/manager/schedule-manage">
              <el-icon><Calendar /></el-icon>
              <span>课表管理</span>
            </el-menu-item>
            <el-menu-item index="/manager/assignment-manage">
              <el-icon><Tickets /></el-icon>
              <span>作业管理</span>
            </el-menu-item>
            <el-menu-item index="/manager/score-manage">
              <el-icon><DataLine /></el-icon>
              <span>成绩管理</span>
            </el-menu-item>
            <el-menu-item index="/manager/documents">
              <el-icon><Document /></el-icon>
              <span>文档管理</span>
            </el-menu-item>
            <el-menu-item index="/manager/user">
              <el-icon><User /></el-icon>
              <span>用户管理</span>
            </el-menu-item>
          </template>
        </el-menu>
      </el-aside>

      <el-container>
        <el-header class="app-header">
          <div class="app-header__title">{{ pageTitle }}</div>
          <el-dropdown @command="handleCommand">
            <div class="app-header__user">
              <el-avatar :size="32" :src="userInfo?.avatar">
                {{ (userInfo?.name || userInfo?.username || '?').slice(0, 1) }}
              </el-avatar>
              <span class="app-header__name">{{ userInfo?.name }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人信息</el-dropdown-item>
                <el-dropdown-item command="password">修改密码</el-dropdown-item>
                <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </el-header>

        <el-main class="app-main">
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import {
  HomeFilled,
  User,
  Calendar,
  Reading,
  Notebook,
  ChatDotRound,
  Document,
  Tickets,
  DataLine,
  Collection,
  DataAnalysis,
  ArrowDown
} from '@element-plus/icons-vue'
import router from '@/router'
import { logout } from '@/utils/auth.js'
import { useUser } from '@/utils/user.js'

const route = useRoute()
const { userInfo } = useUser()

const activeMenu = computed(() => route.path)

const pageTitles = {
  '/manager/home': '系统首页',
  '/manager/chat': '课程助手',
  '/manager/schedule': '我的课表',
  '/manager/assignment': '作业 / DDL',
  '/manager/score': '成绩绩点',
  '/manager/study-plan': '学习计划',
  '/manager/dashboard': '学习数据',
  '/manager/flashcard': '复习卡片',
  '/manager/course': '课程管理',
  '/manager/schedule-manage': '课表管理',
  '/manager/assignment-manage': '作业管理',
  '/manager/score-manage': '成绩管理',
  '/manager/documents': '文档管理',
  '/manager/user': '用户管理',
  '/manager/profile': '个人信息',
  '/manager/password': '修改密码'
}
const pageTitle = computed(() => pageTitles[route.path] || '校园课程智能助手')

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push('/manager/profile')
  } else if (command === 'password') {
    router.push('/manager/password')
  } else if (command === 'logout') {
    logout()
    router.push('/login')
  }
}
</script>

<style scoped>
.app-layout {
  height: 100vh;
  background-color: #f5f7fa;
}
.app-container {
  height: 100%;
}
.app-aside {
  background: linear-gradient(180deg, #1f2d3d, #16222e);
  overflow: hidden;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 60px;
  padding: 0 18px;
  color: #fff;
}
.brand__logo {
  width: 30px;
  height: 30px;
}
.brand__name {
  font-size: 16px;
  font-weight: 600;
  white-space: nowrap;
}
.app-menu {
  border-right: none;
  background-color: transparent;
}
.app-menu :deep(.el-menu-item) {
  color: #c0c8d4;
}
.app-menu :deep(.el-menu-item:hover) {
  background-color: rgba(255, 255, 255, 0.06);
  color: #fff;
}
.app-menu :deep(.el-menu-item.is-active) {
  background: linear-gradient(90deg, #409eff, #4fb0ff);
  color: #fff;
}
.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border-bottom: 1px solid #ebeef5;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}
.app-header__title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}
.app-header__user {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.app-header__name {
  color: #303133;
}
.app-main {
  padding: 20px;
  background-color: #f5f7fa;
  overflow-y: auto;
}
</style>
