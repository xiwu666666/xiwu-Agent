<template>
  <div class="auth-container">
    <div class="auth-card">
      <img class="auth-logo" src="@/assets/imgs/logo.png" alt="" />
      <h1 class="auth-title">注册账号</h1>
      <p class="auth-subtitle">开启你的校园智能助手之旅</p>

      <el-form ref="formRef" :rules="rules" :model="form" label-width="0px" @keyup.enter="register">
        <el-form-item prop="username">
          <el-input
            size="large"
            v-model="form.username"
            placeholder="请输入账号"
            :prefix-icon="User"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            type="password"
            size="large"
            v-model="form.password"
            placeholder="请输入密码"
            :prefix-icon="Lock"
            show-password
          />
        </el-form-item>
        <el-form-item prop="confirmPassword">
          <el-input
            type="password"
            size="large"
            v-model="form.confirmPassword"
            placeholder="请确认密码"
            :prefix-icon="Lock"
            show-password
          />
        </el-form-item>
        <el-button
          size="large"
          type="primary"
          class="auth-submit"
          :loading="loadingValue"
          @click="register"
        >
          注 册
        </el-button>
        <div class="auth-footer">
          已有账号？请
          <router-link class="auth-link" to="/login">登录</router-link>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { User, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { registerApi } from '@/api/auth.js'
import router from '@/router/index.js'

const form = reactive({
  username: '',
  password: '',
  confirmPassword: ''
})

const loadingValue = ref(false)
const formRef = ref()

const validatePass = (rule, value, callback) => {
  if (value === '') {
    callback(new Error('请确认密码'))
  } else if (value !== form.password) {
    callback(new Error('两次密码输入不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  confirmPassword: [{ validator: validatePass, trigger: 'blur' }]
}

const register = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loadingValue.value = true
  try {
    const res = await registerApi(form)
    if (res.code === 200) {
      ElMessage.success('注册成功')
      await router.push('/login')
    }
  } finally {
    loadingValue.value = false
  }
}
</script>

<style scoped>
.auth-container {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 24px;
  background: linear-gradient(135deg, #1f2d3d 0%, #2b4a6f 55%, #409eff 100%);
}
.auth-card {
  width: 400px;
  border-radius: 14px;
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.2);
  padding: 36px 34px 28px;
  text-align: center;
  background-color: #fff;
}
.auth-logo {
  width: 56px;
  height: 56px;
}
.auth-title {
  margin-top: 12px;
  font-size: 22px;
  color: #303133;
}
.auth-subtitle {
  margin: 8px 0 26px;
  color: #909399;
  font-size: 14px;
}
.auth-submit {
  width: 100%;
}
.auth-footer {
  margin-top: 20px;
  text-align: right;
  color: #606266;
  font-size: 14px;
}
.auth-link {
  color: var(--el-color-primary);
  text-decoration: none;
}
</style>
