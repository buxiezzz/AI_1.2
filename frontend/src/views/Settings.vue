<template>
  <div class="max-w-xl mx-auto">
    <!-- 1. 锁屏验证 -->
    <el-card v-if="!authenticated" class="border-none shadow-sm py-6">
      <template #header>
        <div class="font-bold text-slate-700 flex items-center justify-center gap-1">
          🔒 安全验证
        </div>
      </template>
      <div class="space-y-4 max-w-xs mx-auto text-center">
        <div class="text-xs text-slate-400">该页面包含敏感系统级配置，请输入访问密码</div>
        <el-input 
          v-model="inputPassword" 
          type="password" 
          show-password 
          placeholder="请输入访问密码" 
          @keyup.enter="verifyPassword"
        />
        <el-button type="primary" class="w-full" @click="verifyPassword">解锁进入</el-button>
      </div>
    </el-card>

    <!-- 2. 正常配置面板 -->
    <el-card v-else class="border-none shadow-sm" header="⚙️ 系统参数配置">
      <el-form :model="form" label-position="top" class="space-y-4" v-loading="loading">
        
        <el-form-item label="模式切换">
          <div class="flex items-center justify-between bg-slate-50 p-3 rounded-lg border border-slate-100 w-full">
            <div>
              <div class="text-sm font-bold text-slate-700">演示模式 (Demo Mode)</div>
              <div class="text-xs text-slate-400 mt-0.5">开启后将随机生成静态核价数据，无需调用 Dify</div>
            </div>
            <el-switch v-model="form.demo_mode" />
          </div>
        </el-form-item>

        <el-collapse v-model="activeNames">
          <el-collapse-item title="🔌 Dify API 凭证连接" name="dify" v-if="!form.demo_mode">
            <el-form-item label="Dify 服务地址 (Dify Base URL)">
              <el-input v-model="form.dify_base_url" placeholder="http://121.xx.xx.xx/v1" />
            </el-form-item>
            <el-form-item label="API Key">
              <el-input v-model="form.dify_api_key" type="password" show-password placeholder="app-xxxx" />
            </el-form-item>
          </el-collapse-item>
        </el-collapse>

        <div class="flex justify-end pt-4">
          <el-button type="primary" :loading="submitLoading" @click="saveSettings">保存配置</el-button>
        </div>
      </el-form>
    </el-card>

    <div v-if="authenticated" class="mt-4 p-4 bg-blue-50/50 rounded-lg text-xs text-blue-600 border border-blue-100">
      💡 提示：配置变更保存在后端内存中，仅在当前运行生命周期有效。
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import request from '../utils/request'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const submitLoading = ref(false)
const activeNames = ref(['dify'])

// 锁定状态
const authenticated = ref(false)
const inputPassword = ref('')

const form = ref({
  demo_mode: true,
  dify_base_url: '',
  dify_api_key: ''
})

const verifyPassword = () => {
  if (inputPassword.value === '123456') {
    authenticated.value = true
    sessionStorage.setItem('settings_auth', 'true')
    fetchSettings()
  } else {
    ElMessage.error('密码错误，拒绝访问')
  }
}

const fetchSettings = async () => {
  loading.value = true
  try {
    const data = await request.get('/settings') as any
    form.value = data
  } catch (err) {
    ElMessage.error('加载系统配置失败')
  } finally {
    loading.value = false
  }
}

const saveSettings = async () => {
  submitLoading.value = true
  try {
    await request.put('/settings', form.value)
    ElMessage.success('配置已保存并在内存中生效！')
  } catch (err) {
    ElMessage.error('保存配置失败')
  } finally {
    submitLoading.value = false
  }
}

onMounted(() => {
  if (sessionStorage.getItem('settings_auth') === 'true') {
    authenticated.value = true
    fetchSettings()
  }
})
</script>
