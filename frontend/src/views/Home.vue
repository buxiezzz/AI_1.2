<template>
  <div class="space-y-6">
    <!-- 顶部欢迎区 -->
    <div class="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
      <div>
        <h1 class="text-xl font-bold text-slate-800">欢迎使用 自动核价系统 🚀</h1>
        <p class="text-slate-500 text-sm mt-1">今天又是高效的一天，请在左侧菜单栏选择您需要的功能。</p>
      </div>
      <div>
        <el-button type="primary" icon="Search" @click="goPricing">立即核价</el-button>
      </div>
    </div>

    <!-- 数据指标网格 -->
    <div class="grid grid-cols-1 md:grid-cols-4 gap-6">
      <el-card class="border-none shadow-sm" body-class="p-6">
        <div class="flex items-center justify-between">
          <div>
            <div class="text-slate-400 text-sm font-medium">总核价次数</div>
            <div class="text-slate-800 text-3xl font-bold mt-1">362</div>
          </div>
          <div class="p-3 bg-blue-50 rounded-xl text-blue-500 text-2xl font-bold">📊</div>
        </div>
        <div class="text-xs text-slate-400 mt-4">较上月 <span class="text-green-500">+12% ↑</span></div>
      </el-card>

      <el-card class="border-none shadow-sm" body-class="p-6">
        <div class="flex items-center justify-between">
          <div>
            <div class="text-slate-400 text-sm font-medium">配属图纸库</div>
            <div class="text-slate-800 text-3xl font-bold mt-1">118 <span class="text-sm text-slate-400">张</span></div>
          </div>
          <div class="p-3 bg-purple-50 rounded-xl text-purple-500 text-2xl font-bold">📁</div>
        </div>
        <div class="text-xs text-slate-400 mt-4">已解析全网 45 种图纸格式</div>
      </el-card>

      <el-card class="border-none shadow-sm" body-class="p-6">
        <div class="flex items-center justify-between">
          <div>
            <div class="text-slate-400 text-sm font-medium">材料费率项</div>
            <div class="text-slate-800 text-3xl font-bold mt-1">45</div>
          </div>
          <div class="p-3 bg-amber-50 rounded-xl text-amber-500 text-2xl font-bold">🔩</div>
        </div>
        <div class="text-xs text-slate-400 mt-4"><router-link to="/rates" class="text-blue-500">去管理 ➔</router-link></div>
      </el-card>

      <el-card class="border-none shadow-sm" body-class="p-6">
        <div class="flex items-center justify-between">
          <div>
            <div class="text-slate-400 text-sm font-medium">系统算力状态</div>
            <div class="text-green-500 text-xl font-bold mt-2">● 良好</div>
          </div>
          <div class="p-3 bg-green-50 rounded-xl text-green-500 text-2xl font-bold">🛡️</div>
        </div>
        <div class="text-xs text-slate-300 mt-5">Dify Workflows 运行中</div>
      </el-card>
    </div>

    <!-- 下方看板 -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
      <el-card class="md:col-span-2 border-none shadow-sm" header="📌 系统公告 / 快捷提示">
        <div class="space-y-4">
          <div class="p-4 bg-slate-50 rounded-lg border border-slate-100 flex items-start gap-4">
            <span class="text-2xl mt-1">💡</span>
            <div>
              <div class="font-bold text-slate-700">新版本特性已上线</div>
              <div class="text-slate-500 text-sm mt-1">当前 1.3 版本重构了整套架构，全面对接 FastAPI 后端，核价速率获得大幅提高。</div>
            </div>
          </div>
        </div>
      </el-card>

      <el-card class="border-none shadow-sm" header="🛠️ 常用参数设置">
        <div class="space-y-3">
          <div class="flex items-center justify-between text-sm">
            <span class="text-slate-500">PDF 默认渲染 DPI</span>
            <el-tag type="info">200 DPI</el-tag>
          </div>
          <div class="flex items-center justify-between text-sm">
            <span class="text-slate-500">Dify 超时时间</span>
            <el-tag type="warning">{{ systemConfig.api_timeout || 120 }} 秒</el-tag>
          </div>
          <div class="flex items-center justify-between text-sm">
            <span class="text-slate-500">演示模式启用</span>
            <el-tag :type="systemConfig.demo_mode ? 'success' : 'danger'">
              {{ systemConfig.demo_mode ? 'ON' : 'OFF' }}
            </el-tag>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import request from '../utils/request'

const router = useRouter()
const systemConfig = ref({
  demo_mode: false,
  api_timeout: 120
})

const fetchConfig = async () => {
  try {
    const data = await request.get('/settings') as any
    systemConfig.value = data
  } catch (err) {
    console.error('获取系统公告状态失败:', err)
  }
}

const goPricing = () => {
  router.push('/pricing')
}

onMounted(() => {
  fetchConfig()
})
</script>
