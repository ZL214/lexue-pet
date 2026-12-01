<script setup lang="ts">
const theme = {
  token: {
    colorPrimary: '#1E9C7B',
    colorError: '#D5452F',
    colorInfo: '#1E9C7B',
    borderRadius: 10,
    fontFamily:
      '"PingFang SC", "Microsoft YaHei", "Hiragino Sans GB", system-ui, sans-serif',
  },
}
</script>

<template>
  <a-config-provider :theme="theme">
    <router-view />
  </a-config-provider>
</template>
