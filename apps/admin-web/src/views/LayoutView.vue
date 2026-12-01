<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { clearToken, getAdminInfo, getToken, request, setAdminInfo } from '@/api/client'
import type { AdminInfo } from '@/api/types'

const route = useRoute()
const router = useRouter()
const admin = ref<AdminInfo | null>(getAdminInfo<AdminInfo>())

const menuItems = [
  { key: '/questions', label: '题库管理' },
  { key: '/knowledge', label: '知识点与资料' },
  { key: '/rules', label: '规则配置' },
  { key: '/feedback', label: '反馈处理' },
  { key: '/logs', label: '运行日志' },
]

const selectedKeys = computed(() => [route.path])
const pageTitle = computed(() => (route.meta.title as string) || '管理后台')

function onMenuClick({ key }: { key: string }) {
  router.push(key)
}

async function loadAdmin() {
  if (!getToken()) return
  try {
    const data = await request<AdminInfo & { username: string; status: string }>(
      '/admin/auth/me',
    )
    admin.value = data
    setAdminInfo(data)
  } catch {
    // client 已处理 401；这里保留当前页面，避免重复跳转
  }
}

function logout() {
  clearToken()
  message.success('已退出登录')
  router.replace('/login')
}

onMounted(loadAdmin)
</script>

<template>
  <a-layout class="admin-layout">
    <a-layout-sider width="232" class="admin-sider">
      <div class="brand">
        <span class="brand-title">乐学萌宠</span>
        <span class="brand-sub">ADMIN CONSOLE</span>
      </div>
      <a-menu
        class="admin-menu"
        theme="dark"
        mode="inline"
        :selected-keys="selectedKeys"
        :items="menuItems"
        @click="onMenuClick"
      />
      <div class="admin-sider-foot">
        <div>二年级数学 · 演示管理端</div>
        <div>内容审核 / 规则配置 / 反馈处理</div>
      </div>
    </a-layout-sider>

    <a-layout>
      <a-layout-header class="admin-header">
        <div>
          <span class="header-title">{{ pageTitle }}</span>
          <span class="header-sub">乐学萌宠管理后台</span>
        </div>
        <a-space>
          <a-tag color="green">{{ admin?.display_name || '管理员' }}</a-tag>
          <a-button type="text" @click="logout">退出登录</a-button>
        </a-space>
      </a-layout-header>
      <a-layout-content class="admin-content">
        <router-view />
      </a-layout-content>
    </a-layout>
  </a-layout>
</template>
