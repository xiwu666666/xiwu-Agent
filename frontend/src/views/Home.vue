<template>
  <div class="home">
    <div class="home-banner">
      <div class="home-banner__text">
        <div class="home-banner__greeting">{{ greeting }}，{{ userInfo?.name || userInfo?.username }}</div>
        <div class="home-banner__sub">
          今天是 {{ todayText }}，祝你学习顺利。
        </div>
      </div>
      <div class="home-banner__role">
        <el-tag :type="userInfo?.role === 'admin' ? 'warning' : 'success'" effect="plain">
          {{ userInfo?.role === 'admin' ? '管理员' : '学生' }}
        </el-tag>
      </div>
    </div>

    <div class="home-section">
      <div class="home-section__title">快捷入口</div>
      <div class="home-cards">
        <div
          v-for="card in featureCards"
          :key="card.path"
          class="home-card"
          @click="router.push(card.path)"
        >
          <el-icon class="home-card__icon" :size="26" :color="card.color">
            <component :is="card.icon" />
          </el-icon>
          <div class="home-card__title">{{ card.title }}</div>
          <div class="home-card__desc">{{ card.desc }}</div>
        </div>
      </div>
    </div>

    <div v-if="isStudent" class="home-section">
      <div class="home-section__title">
        今日课表
        <el-button text type="primary" @click="router.push('/manager/schedule')">
          查看全部
        </el-button>
      </div>
      <el-card shadow="never">
        <el-table
          :data="todaySchedules"
          v-loading="loading"
          :header-cell-style="{ backgroundColor: '#f5f7fa', color: '#333' }"
          empty-text="今天没有课程安排"
        >
          <el-table-column prop="period" label="节次" width="120" />
          <el-table-column prop="course_name" label="课程" min-width="160" />
          <el-table-column prop="location" label="地点" min-width="140" />
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  ChatDotRound,
  Calendar,
  Notebook,
  Reading,
  Document,
  User,
  Lock,
  School
} from '@element-plus/icons-vue'
import router from '@/router'
import { useUser } from '@/utils/user'
import { listSchedulesApi } from '@/api/schedule'

const { userInfo } = useUser()

const isStudent = computed(() => userInfo.value?.role !== 'admin')

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 6) return '夜深了'
  if (hour < 12) return '早上好'
  if (hour < 18) return '下午好'
  return '晚上好'
})

const todayText = computed(() => {
  const now = new Date()
  const weekdays = ['日', '一', '二', '三', '四', '五', '六']
  return `${now.getFullYear()}年${now.getMonth() + 1}月${now.getDate()}日 星期${weekdays[now.getDay()]}`
})

const commonCards = [
  {
    title: '课程助手',
    desc: '查课表、问资料、定计划',
    icon: ChatDotRound,
    color: '#409eff',
    path: '/manager/chat'
  },
  {
    title: '个人信息',
    desc: '查看与完善个人资料',
    icon: User,
    color: '#67c23a',
    path: '/manager/profile'
  },
  {
    title: '修改密码',
    desc: '更新登录密码',
    icon: Lock,
    color: '#e6a23c',
    path: '/manager/password'
  }
]

const studentCards = [
  {
    title: '我的课表',
    desc: '查看每日课程安排',
    icon: Calendar,
    color: '#909399',
    path: '/manager/schedule'
  },
  {
    title: '学习计划',
    desc: '管理预习与复习计划',
    icon: Notebook,
    color: '#f56c6c',
    path: '/manager/study-plan'
  }
]

const adminCards = [
  {
    title: '课程管理',
    desc: '维护课程信息',
    icon: Reading,
    color: '#909399',
    path: '/manager/course'
  },
  {
    title: '文档管理',
    desc: '上传与管理课程资料',
    icon: Document,
    color: '#67c23a',
    path: '/manager/documents'
  },
  {
    title: '课表管理',
    desc: '维护课程排课信息',
    icon: School,
    color: '#e6a23c',
    path: '/manager/schedule-manage'
  },
  {
    title: '用户管理',
    desc: '管理系统账号',
    icon: User,
    color: '#f56c6c',
    path: '/manager/user'
  }
]

const featureCards = computed(() => [
  ...commonCards,
  ...(isStudent.value ? studentCards : adminCards)
])

const loading = ref(false)
const todaySchedules = ref([])

async function loadTodaySchedules() {
  if (!isStudent.value) return
  loading.value = true
  try {
    const today = new Date()
    const date = [
      today.getFullYear(),
      String(today.getMonth() + 1).padStart(2, '0'),
      String(today.getDate()).padStart(2, '0')
    ].join('-')
    const res = await listSchedulesApi({ page: 1, page_size: 20, date })
    if (res.code === 200) {
      todaySchedules.value = res.data?.list || []
    }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadTodaySchedules()
})
</script>

<style scoped>
.home {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.home-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 28px 32px;
  border-radius: 10px;
  color: #fff;
  background: linear-gradient(120deg, #409eff, #79bbff);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.25);
}
.home-banner__greeting {
  font-size: 24px;
  font-weight: 600;
}
.home-banner__sub {
  margin-top: 8px;
  font-size: 14px;
  opacity: 0.9;
}
.home-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.home-section__title {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 16px;
  font-weight: bold;
  color: #303133;
}
.home-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
}
.home-card {
  padding: 20px;
  border-radius: 8px;
  background-color: #fff;
  cursor: pointer;
  transition: box-shadow 0.2s, transform 0.2s;
}
.home-card:hover {
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.08);
  transform: translateY(-2px);
}
.home-card__icon {
  margin-bottom: 12px;
}
.home-card__title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}
.home-card__desc {
  margin-top: 6px;
  font-size: 13px;
  color: #909399;
}
</style>
