<template>
  <div class="score-page">
    <el-card shadow="never">
      <template #header>
        <div class="card-title">我的成绩</div>
      </template>
      <div class="tip">绩点采用 4.0 标准换算，GPA 按学分加权</div>

      <div class="stat-grid">
        <div class="stat">
          <div class="stat__num">{{ summary?.gpa ?? '—' }}</div>
          <div class="stat__label">GPA（4.0 制）</div>
        </div>
        <div class="stat">
          <div class="stat__num">{{ summary?.average ?? '—' }}</div>
          <div class="stat__label">加权平均分</div>
        </div>
        <div class="stat">
          <div class="stat__num">{{ summary?.courses?.length ?? 0 }}</div>
          <div class="stat__label">已修课程</div>
        </div>
        <div class="stat">
          <div class="stat__num stat__num--weak">
            {{ summary?.weakest ? `${summary.weakest.course_name} ${summary.weakest.score}` : '—' }}
          </div>
          <div class="stat__label">最弱科目</div>
        </div>
      </div>

      <el-table
        :data="summary?.courses || []"
        v-loading="loading"
        :header-cell-style="{ backgroundColor: '#f5f7fa', color: '#333' }"
      >
        <el-table-column label="课程" min-width="200">
          <template #default="{ row }">
            {{ row.course_name }}
            <span class="course-code">（{{ row.course_code }}）</span>
          </template>
        </el-table-column>
        <el-table-column prop="credit" label="学分" width="100">
          <template #default="{ row }">{{ row.credit ?? '-' }}</template>
        </el-table-column>
        <el-table-column label="成绩" width="100">
          <template #default="{ row }">
            <span class="score" :class="scoreClass(row.score)">{{ row.score }}</span>
          </template>
        </el-table-column>
        <el-table-column label="绩点" width="100">
          <template #default="{ row }">{{ row.gpa_point.toFixed(1) }}</template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
defineOptions({ name: 'Score' })
import { onMounted, ref } from 'vue'
import { getMyScoresApi } from '@/api/score'

const loading = ref(false)
const summary = ref(null)

function scoreClass(score) {
  if (score >= 90) return 'score--high'
  if (score < 80) return 'score--low'
  return ''
}

async function load() {
  loading.value = true
  try {
    const res = await getMyScoresApi()
    if (res.code === 200) {
      summary.value = res.data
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
.stat__num--weak {
  font-size: 15px;
  line-height: 34px;
  color: #e6a23c;
}
.stat__label {
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}
.course-code {
  color: #909399;
  font-size: 13px;
}
.score {
  font-weight: 600;
}
.score--high {
  color: #67c23a;
}
.score--low {
  color: #f56c6c;
}
</style>
