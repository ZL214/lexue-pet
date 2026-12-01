<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { request, setAdminInfo, setToken } from '@/api/client'
import type { AdminInfo } from '@/api/types'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const form = reactive({ username: 'admin', password: '' })

interface LoginResult {
  access_token: string
  admin: AdminInfo
}

async function submit() {
  if (!form.username.trim() || !form.password.trim()) {
    message.warning('请输入管理员账号和密码')
    return
  }
  loading.value = true
  try {
    const data = await request<LoginResult>('/admin/auth/login', {
      method: 'POST',
      body: { username: form.username.trim(), password: form.password },
    })
    setToken(data.access_token)
    setAdminInfo(data.admin)
    message.success('登录成功')
    const redirect = (route.query.redirect as string) || '/questions'
    router.replace(redirect)
  } catch (error) {
    message.error(error instanceof Error ? error.message : '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-kicker">Lexue Pet · Admin</div>
      <div class="login-title">乐学萌宠管理后台</div>
      <div class="login-sub">内容审核、规则配置与反馈处理</div>

      <a-form layout="vertical" :model="form" @finish="submit">
        <a-form-item label="管理员账号">
          <a-input v-model:value="form.username" size="large" placeholder="username" />
        </a-form-item>
        <a-form-item label="密码">
          <a-input-password
            v-model:value="form.password"
            size="large"
            placeholder="password"
            @press-enter="submit"
          />
        </a-form-item>
        <a-button type="primary" block size="large" :loading="loading" html-type="submit">
          登录管理后台
        </a-button>
      </a-form>

      <div class="login-foot">本地演示种子账号：admin / Admin@123</div>
    </div>
  </div>
</template>
