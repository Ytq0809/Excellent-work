<script setup lang="ts">
import { RouterView, useRoute } from 'vue-router'

const route = useRoute()
</script>

<template>
  <div id="app-layout">
    <!-- 导航 -->
    <el-menu
      :default-active="route.path"
      mode="horizontal"
      router
      class="top-nav"
    >
      <el-menu-item index="/chat">
        <el-icon><ChatDotRound /></el-icon>
        智能问答
      </el-menu-item>
      <el-menu-item index="/knowledge">
        <el-icon><FolderOpened /></el-icon>
        知识库管理
      </el-menu-item>
    </el-menu>

    <!-- 主内容 -->
    <main class="main-content">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
#app-layout {
  display: flex;
  flex-direction: column;
  height: 100vh;
}

.top-nav {
  padding: 0 16px;
}

.main-content {
  flex: 1;
  overflow-y: auto;
}
</style>
