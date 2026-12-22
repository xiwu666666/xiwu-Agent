<template>
  <div>
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <div class="card-title">成绩管理</div>
          <el-button type="primary" :icon="Plus" @click="handleCreate">录入成绩</el-button>
        </div>
      </template>

      <div class="toolbar">
        <el-input
          v-model="keywords"
          placeholder="按账号查询"
          style="width: 240px"
          clearable
          @keyup.enter="load"
          @clear="load"
        />
        <el-button type="primary" :icon="Search" @click="load">查询</el-button>
      </div>

      <el-table
        :data="tableData"
        v-loading="loading"
        :header-cell-style="{ backgroundColor: '#f5f7fa', color: '#333' }"
      >
        <el-table-column prop="name" label="姓名" width="120" />
        <el-table-column prop="username" label="账号" width="140" />
        <el-table-column label="课程" min-width="180">
          <template #default="{ row }">
            {{ row.course_name }}
            <span class="code">（{{ row.course_code }}）</span>
          </template>
        </el-table-column>
        <el-table-column label="成绩" width="100">
          <template #default="{ row }">
            <span class="score" :class="scoreClass(row.score)">{{ row.score }}</span>
          </template>
        </el-table-column>
        <el-table-column label="绩点" width="90">
          <template #default="{ row }">{{ row.gpa_point.toFixed(1) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text bg @click="handleEdit(row)">编辑</el-button>
            <el-button type="danger" text bg @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑成绩' : '录入成绩'" width="460">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="学生" prop="user_id">
          <el-select v-model="form.user_id" filterable placeholder="请选择学生" style="width: 100%">
            <el-option
              v-for="u in users"
              :key="u.id"
              :label="`${u.name}（${u.username}）`"
              :value="u.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="课程" prop="course_id">
          <el-select v-model="form.course_id" filterable placeholder="请选择课程" style="width: 100%">
            <el-option
              v-for="c in courses"
              :key="c.id"
              :label="`${c.name}（${c.code || '-'}）`"
              :value="c.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="成绩" prop="score">
          <el-input-number
            v-model="form.score"
            :min="0"
            :max="100"
            :precision="1"
            :step="1"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="formLoading" @click="handleSave">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
defineOptions({ name: 'ScoreManage' })
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import { createScoreApi, deleteScoreApi, listScoresApi, updateScoreApi } from '@/api/score'
import { listCoursesApi } from '@/api/course'
import { getUserPageList } from '@/api/user'

const loading = ref(false)
const keywords = ref('')
const tableData = ref([])

const users = ref([])
const courses = ref([])

const dialogVisible = ref(false)
const formRef = ref()
const formLoading = ref(false)
const form = reactive({ id: null, user_id: null, course_id: null, score: 0 })
const rules = {
  user_id: [{ required: true, message: '请选择学生', trigger: 'change' }],
  course_id: [{ required: true, message: '请选择课程', trigger: 'change' }],
  score: [{ required: true, message: '请输入成绩', trigger: 'blur' }]
}

function scoreClass(score) {
  if (score >= 90) return 'score--high'
  if (score < 80) return 'score--low'
  return ''
}

const load = async () => {
  loading.value = true
  try {
    const res = await listScoresApi({ username: keywords.value || undefined })
    if (res.code === 200) {
      tableData.value = res.data || []
    }
  } finally {
    loading.value = false
  }
}

async function loadOptions() {
  const [userRes, courseRes] = await Promise.all([
    getUserPageList({ page: 1, page_size: 1000 }),
    listCoursesApi({})
  ])
  if (userRes.code === 200) users.value = userRes.data?.list || []
  if (courseRes.code === 200) courses.value = courseRes.data || []
}

function resetForm() {
  Object.assign(form, { id: null, user_id: null, course_id: null, score: 0 })
}

function handleCreate() {
  resetForm()
  dialogVisible.value = true
}

function handleEdit(row) {
  Object.assign(form, { id: row.id, user_id: row.user_id, course_id: row.course_id, score: row.score })
  dialogVisible.value = true
}

const handleSave = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  formLoading.value = true
  try {
    const payload = { user_id: form.user_id, course_id: form.course_id, score: form.score }
    const res = form.id
      ? await updateScoreApi(form.id, { score: form.score })
      : await createScoreApi(payload)
    if (res.code === 200) {
      ElMessage.success('操作成功')
      dialogVisible.value = false
      load()
    }
  } finally {
    formLoading.value = false
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确认删除「${row.name}」在「${row.course_name}」的成绩？`, '确认删除', {
    type: 'warning'
  }).then(async () => {
    const res = await deleteScoreApi(row.id)
    if (res.code === 200) {
      ElMessage.success('已删除')
      load()
    }
  })
}

onMounted(() => {
  load()
  loadOptions()
})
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
.toolbar {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
}
.code {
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
