<template>
  <div class="dashboard-page">
    <el-card v-loading="loading" shadow="never">
      <template #header>
        <div class="card-title">学习数据</div>
      </template>
      <div class="tip">你的学习行为与 AI 助手使用情况统计</div>

      <template v-if="stats">
        <div class="stat-grid">
          <div class="stat">
            <div class="stat__num">{{ stats.messages }}</div>
            <div class="stat__label">累计对话消息</div>
          </div>
          <div class="stat">
            <div class="stat__num">{{ stats.conversations }}</div>
            <div class="stat__label">会话数</div>
          </div>
          <div class="stat">
            <div class="stat__num">{{ stats.documents }}</div>
            <div class="stat__label">课程资料</div>
          </div>
          <div class="stat">
            <div class="stat__num warn">{{ stats.pending_assignments }}</div>
            <div class="stat__label">待完成作业</div>
          </div>
          <div class="stat">
            <div class="stat__num">{{ stats.score_summary?.gpa ?? '—' }}</div>
            <div class="stat__label">GPA（4.0 制）</div>
          </div>
          <div class="stat">
            <div class="stat__num">{{ stats.schedules }}</div>
            <div class="stat__label">课表课程</div>
          </div>
          <div class="stat">
            <div class="stat__num">{{ stats.plans }}</div>
            <div class="stat__label">学习计划</div>
          </div>
          <div class="stat">
            <div class="stat__num">{{ stats.score_summary?.average ?? '—' }}</div>
            <div class="stat__label">加权平均分</div>
          </div>
        </div>

        <el-card class="remind-box" shadow="never">
          <template #header>
            <div class="box-title">学习提醒</div>
          </template>
          <div class="remind">
            <div class="remind-item">
              <span class="remind-label">最近的作业截止</span>
              <span class="remind-value" :class="{ warn: stats.pending_assignments }">
                {{ stats.next_due_at || '暂无待办作业' }}
              </span>
            </div>
            <div class="remind-item">
              <span class="remind-label">最弱科目</span>
              <span class="remind-value">
                {{
                  stats.score_summary?.weakest
                    ? `${stats.score_summary.weakest.course_name}（${stats.score_summary.weakest.score} 分）`
                    : '—'
                }}
              </span>
            </div>
          </div>
        </el-card>
      </template>
      <el-empty v-else-if="!loading" description="暂无数据" />
    </el-card>
  </div>
</template>

<script setup>
defineOptions({ name: 'Dashboard' })
import { onMounted, ref } from 'vue'
import { getMyStatsApi } from '@/api/stats'

const loading = ref(false)
const stats = ref(null)

async function load() {
  loading.value = true
  try {
    const res = await getMyStatsApi()
    if (res.code === 200) {
      stats.value = res.data
    }
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.card-title {
  font-size: 16px;
  font-weight: bold;
}
.tip {
  margin: 2px 0 16px;
  color: #909399;
  font-size: 13px;
}
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}
.stat {
  padding: 18px 16px;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  text-align: center;
  background: linear-gradient(180deg, #fff, #fafcff);
}
.stat__num {
  font-size: 26px;
  font-weight: 600;
  color: #409eff;
}
.stat__num.warn {
  color: #f56c6c;
}
.stat__label {
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}
.box-title {
  font-size: 14px;
  font-weight: 600;
}
.remind-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f0f2f5;
  font-size: 13px;
}
.remind-item:last-of-type {
  border-bottom: none;
}
.remind-label {
  color: #909399;
}
.remind-value {
  color: #303133;
  font-weight: 500;
}
.remind-value.warn {
  color: #f56c6c;
}
</style>
