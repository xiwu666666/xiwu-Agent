<template>
  <div class="assignment-page">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <div class="card-title">作业与截止日期</div>
          <el-radio-group v-model="filter" size="small">
            <el-radio-button value="all">全部（{{ assignments.length }}）</el-radio-button>
            <el-radio-button value="pending">
              未完成（{{ pendingCount }}）
            </el-radio-button>
            <el-radio-button value="done">已完成（{{ doneCount }}）</el-radio-button>
          </el-radio-group>
        </div>
      </template>

      <div v-loading="loading" class="cards">
        <div
          v-for="item in filtered"
          :key="item.id"
          class="asg"
          :class="{ 'asg--done': item.status === 'done' }"
        >
          <div class="asg__head">
            <strong class="asg__title">{{ item.title }}</strong>
            <span class="due" :class="dueClass(item)">{{ dueLabel(item) }}</span>
          </div>
          <p v-if="item.description" class="asg__desc">{{ item.description }}</p>
          <div class="asg__foot">
            <span class="asg__meta">
              {{ item.course_name ? `${item.course_name}（${item.course_code}）` : '未关联课程' }}
              · 截止 {{ item.due_at }}
            </span>
            <el-button
              size="small"
              :type="item.status === 'done' ? 'info' : 'success'"
              plain
              @click="toggle(item)"
            >
              {{ item.status === 'done' ? '标记未完成' : '标记完成' }}
            </el-button>
          </div>
        </div>
        <el-empty v-if="!filtered.length && !loading" description="没有符合条件的作业" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
defineOptions({ name: 'Assignment' })
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { listMyAssignmentsApi, toggleAssignmentApi } from '@/api/assignment'

const loading = ref(false)
const assignments = ref([])
const filter = ref('all')

const pendingCount = computed(
  () => assignments.value.filter((a) => a.status === 'pending').length
)
const doneCount = computed(
  () => assignments.value.filter((a) => a.status === 'done').length
)
const filtered = computed(() => {
  if (filter.value === 'all') return assignments.value
  return assignments.value.filter((a) => a.status === filter.value)
})

function dueLabel(a) {
  if (a.status === 'done') return '已完成'
  if (a.overdue) return `已逾期 ${Math.abs(a.days_left).toFixed(1)} 天`
  if (a.days_left <= 1) return '即将截止'
  return `剩余 ${a.days_left} 天`
}

function dueClass(a) {
  if (a.status === 'done') return 'due--ok'
  if (a.overdue) return 'due--danger'
  return ''
}

async function load() {
  loading.value = true
  try {
    const res = await listMyAssignmentsApi()
    if (res.code === 200) {
      assignments.value = res.data || []
    }
  } finally {
    loading.value = false
  }
}

async function toggle(item) {
  const next = item.status === 'done' ? 'pending' : 'done'
  const res = await toggleAssignmentApi(item.id, next)
  if (res.code === 200) {
    ElMessage.success(next === 'done' ? '已标记完成' : '已标记未完成')
    load()
  }
}

onMounted(load)
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-title {
  font-size: 16px;
  font-weight: bold;
}
.cards {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 120px;
}
.asg {
  padding: 16px;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  background: #fff;
  transition: box-shadow 0.2s;
}
.asg:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}
.asg--done {
  opacity: 0.62;
}
.asg__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.asg__title {
  font-size: 15px;
  color: #303133;
}
.due {
  flex-shrink: 0;
  padding: 3px 12px;
  border-radius: 999px;
  font-size: 12px;
  background: #fdf6ec;
  color: #e6a23c;
}
.due--danger {
  background: #fef0f0;
  color: #f56c6c;
}
.due--ok {
  background: #f0f9eb;
  color: #67c23a;
}
.asg__desc {
  margin: 10px 0;
  color: #606266;
  font-size: 14px;
}
.asg__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.asg__meta {
  color: #909399;
  font-size: 12px;
}
</style>
