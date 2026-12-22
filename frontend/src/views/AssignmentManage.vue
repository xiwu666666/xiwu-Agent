<template>
  <div>
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <div class="card-title">作业管理</div>
          <el-button type="primary" :icon="Plus" @click="handleCreate">布置作业</el-button>
        </div>
      </template>

      <div class="toolbar">
        <el-input
          v-model="params.username"
          placeholder="按账号查询"
          style="width: 200px"
          clearable
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-select
          v-model="params.status"
          placeholder="状态"
          clearable
          style="width: 130px"
          @change="handleSearch"
        >
          <el-option label="未完成" value="pending" />
          <el-option label="已完成" value="done" />
        </el-select>
        <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
      </div>

      <el-table
        :data="tableData"
        v-loading="loading"
        :header-cell-style="{ backgroundColor: '#f5f7fa', color: '#333' }"
      >
        <el-table-column prop="name" label="姓名" width="110" />
        <el-table-column prop="username" label="账号" width="130" />
        <el-table-column label="课程" min-width="150">
          <template #default="{ row }">{{ row.course_name || '未关联' }}</template>
        </el-table-column>
        <el-table-column prop="title" label="标题" min-width="180" show-overflow-tooltip />
        <el-table-column prop="due_at" label="截止时间" width="150" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'done' ? 'success' : 'warning'">
              {{ row.status === 'done' ? '已完成' : '未完成' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text bg @click="handleEdit(row)">编辑</el-button>
            <el-button type="danger" text bg @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑作业' : '布置作业'" width="520">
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
        <el-form-item label="课程">
          <el-select
            v-model="form.course_id"
            filterable
            clearable
            placeholder="可选"
            style="width: 100%"
          >
            <el-option
              v-for="c in courses"
              :key="c.id"
              :label="`${c.name}（${c.code || '-'}）`"
              :value="c.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="标题" prop="title">
          <el-input v-model="form.title" placeholder="例如：完成第三章课后习题" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="截止时间" prop="due_at">
          <el-date-picker
            v-model="form.due_at"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择截止时间"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="form.status">
            <el-radio value="pending">未完成</el-radio>
            <el-radio value="done">已完成</el-radio>
          </el-radio-group>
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
defineOptions({ name: 'AssignmentManage' })
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import {
  createAssignmentApi,
  deleteAssignmentApi,
  listAssignmentsApi,
  updateAssignmentApi
} from '@/api/assignment'
import { listCoursesApi } from '@/api/course'
import { getUserPageList } from '@/api/user'

const loading = ref(false)
const params = reactive({ username: '', status: '' })
const tableData = ref([])

const users = ref([])
const courses = ref([])

const dialogVisible = ref(false)
const formRef = ref()
const formLoading = ref(false)
const form = reactive({
  id: null,
  user_id: null,
  course_id: null,
  title: '',
  description: '',
  due_at: null,
  status: 'pending'
})
const rules = {
  user_id: [{ required: true, message: '请选择学生', trigger: 'change' }],
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  due_at: [{ required: true, message: '请选择截止时间', trigger: 'change' }]
}

const load = async () => {
  loading.value = true
  try {
    const res = await listAssignmentsApi({
      username: params.username || undefined,
      status: params.status || undefined
    })
    if (res.code === 200) {
      tableData.value = res.data || []
    }
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  load()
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
  Object.assign(form, {
    id: null,
    user_id: null,
    course_id: null,
    title: '',
    description: '',
    due_at: null,
    status: 'pending'
  })
}

function handleCreate() {
  resetForm()
  dialogVisible.value = true
}

function handleEdit(row) {
  Object.assign(form, {
    id: row.id,
    user_id: row.user_id,
    course_id: row.course_id,
    title: row.title,
    description: row.description || '',
    due_at: row.due_at,
    status: row.status
  })
  dialogVisible.value = true
}

const handleSave = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  formLoading.value = true
  try {
    const payload = {
      user_id: form.user_id,
      course_id: form.course_id || null,
      title: form.title,
      description: form.description || null,
      due_at: form.due_at,
      status: form.status
    }
    const res = form.id
      ? await updateAssignmentApi(form.id, payload)
      : await createAssignmentApi(payload)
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
  ElMessageBox.confirm(`确认删除作业「${row.title}」？`, '确认删除', { type: 'warning' }).then(
    async () => {
      const res = await deleteAssignmentApi(row.id)
      if (res.code === 200) {
        ElMessage.success('已删除')
        load()
      }
    }
  )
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
</style>
