<template>
  <el-container class="h-screen">
    <!-- 侧边栏 (Sidebar) 浅灰背景，与主区 #f8fafc 形成优雅的色阶对比 -->
    <el-aside width="240px" class="bg-slate-100 flex flex-col border-r border-slate-200">
      <!-- 标志 (Logo) 左对齐布局 -->
      <div class="h-16 flex items-center px-5 border-b border-slate-200">
        <div class="flex items-center gap-2">
          <!-- 拔高图片物理高度档位 (h-11) 稍微拉大，强化视觉焦点 -->
          <img :src="'/logo.png'" class="h-11 object-contain" @error="(e: any) => e.target.style.display = 'none'" />
          <span class="text-2xl" id="fallback-logo" v-show="false">⚙️</span>
          
          <!-- 套用 justify-center 达成侧向绝对绝对居中 -->
          <div class="flex flex-col justify-center">
            <span class="text-slate-800 font-black text-2xl tracking-wide">&nbsp;&nbsp;武汉先惠</span>
            <span class="text-blue-500 font-bold text-2xs mt-0.5">AI智能核价平台</span>
          </div>
        </div>
      </div>
      
      <!-- 菜单 (Menu) -->
      <el-menu
        active-text-color="#3b82f6"
        background-color="#f1f5f9"
        class="border-none flex-1"
        text-color="#475569"
        :default-active="$route.path"
        router
      >
        <el-menu-item index="/home" class="hover:bg-slate-200">
          <el-icon><Odometer /></el-icon>
          <span>🏠 仪表盘</span>
        </el-menu-item>
        <el-menu-item index="/pricing" class="hover:bg-slate-200">
          <el-icon><Search /></el-icon>
          <span>🔍 智能核价</span>
        </el-menu-item>
        <el-menu-item index="/batch_pricing" class="hover:bg-slate-200">
          <el-icon><Files /></el-icon>
          <span>📋 批量核价</span>
        </el-menu-item>
        <el-menu-item index="/rates" class="hover:bg-slate-200">
          <el-icon><Coin /></el-icon>
          <span>🗃️ 费率管理</span>
        </el-menu-item>
        <el-menu-item index="/history" class="hover:bg-slate-200">
          <el-icon><Tickets /></el-icon>
          <span>📜 核价历史</span>
        </el-menu-item>
        <el-menu-item index="/settings" class="hover:bg-slate-200">
          <el-icon><Setting /></el-icon>
          <span>⚙️ 系统设置</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    
    <!-- 右侧内容 -->
    <el-container>
      <!-- 顶栏 (Header) -->
      <el-header class="bg-white border-b border-slate-200 flex items-center justify-between px-6 h-16 shadow-sm">
        <div class="font-medium text-slate-700 flex items-center gap-2">
          <span>{{ currentTitle }}</span>
        </div>
        <div class="flex items-center gap-4">
          <el-tag type="info" size="small" effect="plain">标准版 v1.3</el-tag>
        </div>
      </el-header>
      
      <!-- 主区 (Main) -->
      <el-main class="bg-slate-50 p-6 overflow-y-auto">
        <!-- 路由动画或普通卡片容器 -->
        <router-view v-slot="{ Component }">
          <keep-alive>
            <component :is="Component" />
          </keep-alive>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const currentTitle = computed(() => {
  switch (route.path) {
    case '/home': return '🏭 系统概况 / Dashboard'
    case '/pricing': return '🔍 智能分析核价'
    case '/rates': return '🗃️ 基础数据费率库'
    case '/history': return '📜 核价历史与汇总'
    default: return '智能核价'
  }
})
</script>

<style scoped>
/* 覆盖 Element Plus 菜单激活时的背景：与蓝色高亮呼应 */
.el-menu-item.is-active {
  background-color: rgba(59, 130, 246, 0.05) !important;
}
/* 稍微增大菜单标签字体，增强辨识度 */
.el-menu-item {
  font-size: 15px !important;
}
</style>
