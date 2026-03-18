<template>
  <div class="space-y-6">
    <!-- 顶部上传区 -->
    <el-card class="border-none shadow-sm" body-class="p-6">
      <div class="font-bold text-slate-800 mb-4">📤 上传图纸</div>
      <el-upload
        class="upload-area"
        drag
        action="#"
        :auto-upload="false"
        :on-change="handleFileChange"
        :show-file-list="false"
      >
        <el-icon class="text-4xl text-slate-400 mb-1"><UploadFilled /></el-icon>
        <div class="el-upload__text">
          将图纸文件拖拽至此处，或 <em class="text-blue-500">点击选择</em>
        </div>
        <template #tip>
          <div class="text-xs text-slate-400 mt-2 text-center">支持 PDF、PNG、JPG、JPEG、WEBP 格式</div>
        </template>
      </el-upload>
    </el-card>

    <div v-if="!file" class="flex flex-col items-center justify-center pt-32 text-slate-400">
      <span class="text-4xl mb-2">📎</span>
      <span class="text-sm">上传一张图纸后，AI 将自动提取特征并核算价格</span>
    </div>

    <!-- 并排容器：预览与详情 -->
    <div v-else class="grid grid-cols-1 md:grid-cols-3 gap-6">
      
      <!-- 左：图纸预览 -->
      <el-card class="border-none shadow-sm flex flex-col" header="🖼️ 图纸预览">
        <div class="flex-1 flex items-center justify-center p-2 bg-slate-100 rounded-lg min-h-[300px]">
          <el-image 
            v-if="previewUrl" 
            :src="previewUrl" 
            fit="contain" 
            class="rounded max-h-[500px]"
            :preview-src-list="[previewUrl]"
          />
          <el-skeleton v-else :rows="5" animated />
        </div>
        <div class="mt-2 text-xs text-slate-500">文件名：{{ file.name }}</div>

        <!-- 🚀 AI 备注与建议面板 -->
        <div v-if="result && result.notes" class="mt-4 p-3 bg-blue-50/50 rounded-lg border border-blue-100 flex-shrink-0">
          <div class="text-xs font-bold text-blue-600 mb-1 flex items-center gap-1">
            <span>📝 AI 意见反馈</span>
          </div>
          <div class="text-xs text-slate-600 leading-relaxed whitespace-pre-line">
            {{ result.notes }}
          </div>
        </div>
      </el-card>

      <!-- 右：核价参数与明细 -->
      <div class="md:col-span-2 space-y-6">
        
        <!-- 基础操作 -->
        <el-card class="border-none shadow-sm" header="💡 核价参数（可手动修正）">
          <el-form :model="form" label-position="top" class="grid grid-cols-3 gap-4">
            <el-form-item label="材料/材质">
              <el-input v-model="form.material" placeholder="计算中..." />
            </el-form-item>
            <el-form-item label="工序工艺">
              <el-input v-model="form.process" placeholder="计算中..." />
            </el-form-item>
            <el-form-item label="核价数量(件)">
              <el-input-number v-model="form.quantity" :min="1" class="w-full" />
            </el-form-item>
          </el-form>
          <div class="flex justify-end mt-4">
            <el-button type="primary" :loading="analyzing" @click="triggerAnalyze">⚙️ 重新核算</el-button>
          </div>
        </el-card>

        <!-- 详细卡片 -->
        <el-card v-if="result" class="border-none shadow-sm" body-class="p-6">
          <div class="flex items-center justify-between border-b border-slate-100 pb-4">
            <div>
              <h2 class="text-xl font-bold text-slate-800">{{ result.part_name || '未命名零件' }}</h2>
              <span class="text-xs text-slate-400">核价状态：{{ result.status }}</span>
            </div>
            <div class="text-right" v-if="result.confidence">
              <div class="text-xs text-slate-400">AI 置信度</div>
              <div class="text-xl font-bold text-blue-500">{{ (result.confidence * 100).toFixed(0) }}%</div>
            </div>
          </div>

          <!-- 定价信息概览 -->
          <div class="grid grid-cols-3 gap-4 mt-6">
            <div class="bg-slate-50 p-4 rounded-xl border border-slate-100">
              <div class="text-slate-400 text-xs">零件单价</div>
              <div class="text-red-500 text-xl font-bold mt-1">¥ {{ result.unit_price?.toFixed(2) }}</div>
            </div>
            <div class="bg-slate-50 p-4 rounded-xl border border-slate-100">
              <div class="text-slate-400 text-xs">数量</div>
              <div class="text-slate-700 text-xl font-bold mt-1">{{ result.quantity }} <span class="text-xs font-normal">件</span></div>
            </div>
            <div class="bg-slate-50 p-4 rounded-xl border border-slate-100">
              <div class="text-slate-400 text-xs">金额小计</div>
              <div class="text-slate-800 text-xl font-bold mt-1">¥ {{ result.total_price?.toFixed(2) }}</div>
            </div>
          </div>

          <!-- 详细二级分解明细 (平铺展示) -->
          <div class="mt-6" v-if="result._detail">
            <div class="text-sm font-bold text-slate-700 mb-3">💰 费用明细核算清单</div>
            <div class="space-y-4">
              
              <!-- 1. 材料费 -->
              <div class="bg-slate-50/80 p-3 rounded-lg border border-slate-100">
                <div class="text-xs font-bold text-slate-500 mb-2 flex items-center gap-1">
                  <span>📦 材料费明细</span>
                </div>
                <el-table :data="[{ spec: result._detail.material_spec, weight: result._detail.weight, rate: result._detail.mat_rate, cost: result._detail.raw_material_cost }]" size="small" border stripe class="rounded overflow-hidden">
                  <el-table-column prop="spec" label="材质牌号" />
                  <el-table-column prop="weight" label="估算重量" width="75" align="center" />
                  <el-table-column prop="rate" label="单耗(/kg)" width="80" align="center" />
                  <el-table-column prop="cost" label="小计" width="80" align="right">
                    <template #default="scope">¥ {{ scope.row.cost?.toFixed(2) }}</template>
                  </el-table-column>
                </el-table>
              </div>

              <!-- 2. 加工费 -->
              <div class="bg-slate-50/80 p-3 rounded-lg border border-slate-100">
                <div class="text-xs font-bold text-slate-500 mb-2 flex items-center gap-1">
                  <span>⚙️ 加工费明细</span>
                </div>
                <el-table :data="result._detail.machining_breakdown" size="small" border stripe class="rounded overflow-hidden">
                  <el-table-column prop="station" label="工序名称" />
                  <el-table-column prop="hours" label="工时(h)" width="70" align="center" />
                  <el-table-column prop="rate" label="单价(/h)" width="75" align="center" />
                  <el-table-column prop="cost" label="小计" width="80" align="right" />
                </el-table>
                <div class="text-right mt-1.5 text-xs font-bold text-orange-600">加工费合计: ¥ {{ result._detail.machining_cost?.toFixed(2) }}</div>
              </div>

              <!-- 3. 表饰费 -->
              <div class="bg-slate-50/80 p-3 rounded-lg border border-slate-100">
                <div class="text-xs font-bold text-slate-500 mb-2 flex items-center gap-1">
                  <span>🎨 表面处理/热处理明细</span>
                </div>
                <el-table :data="result._detail.surf_breakdown" size="small" border stripe class="rounded overflow-hidden" v-if="result._detail.surf_breakdown?.length">
                  <el-table-column prop="name" label="处理项" />
                  <el-table-column prop="kg" label="重量" width="70" align="center" />
                  <el-table-column prop="rate" label="单价/kg" width="75" align="center" />
                  <el-table-column prop="cost" label="小计" width="80" align="right" />
                </el-table>
                <div v-else class="text-xs text-slate-400 text-center py-2">无表面处理/热处理杂项</div>
                <div class="text-right mt-1.5 text-xs font-bold text-red-600">外加工合计: ¥ {{ result._detail.surface_cost?.toFixed(2) }}</div>
              </div>

            </div>
          </div>
        </el-card>

      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { UploadFilled } from '@element-plus/icons-vue'
import request from '../utils/request'
import { ElMessage } from 'element-plus'

const file = ref<File | null>(null)
const previewUrl = ref<string>('')
const analyzing = ref(false)
const result = ref<any>(null)
let pollTimer: any = null // 🚀 局部轮询定时器

const form = reactive({
  material: '',
  process: '',
  quantity: 1
})

const handleFileChange = (uploadFile: any) => {
  file.value = uploadFile.raw
  if (file.value) {
    fetchPreview(file.value)
    triggerAnalyze()
  }
}

const fetchPreview = async (f: File) => {
  const formData = new FormData()
  formData.append('file', f)
  try {
    const resp = await request.post('/pricing/preview', formData, { responseType: 'blob' })
    previewUrl.value = URL.createObjectURL(resp as unknown as Blob)
  } catch (err) {
    ElMessage.warning('未能生成高清预览，请直接查看结果文件。')
  }
}

// 🚀 重构：配合 Celery 异步进行状态轮询
const triggerAnalyze = async () => {
  if (!file.value) return
  analyzing.value = true
  result.value = null // 清空上次结果
  
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }

  const formData = new FormData()
  formData.append('file', file.value)
  
  try {
    const resp = await request.post('/pricing/analyze', formData) as any
    if (resp.status === 'processing' && resp.task_id) {
      
      pollTimer = setInterval(async () => {
        try {
          const statusResp = await request.get(`/pricing/status/${resp.task_id}`) as any
          
          if (statusResp.status === 'success') {
            const data = statusResp.result
            result.value = data
            form.material = data.material || ''
            form.process = data.process || ''
            form.quantity = data.quantity || 1
            ElMessage.success('核价计算成功！')
            analyzing.value = false
            clearInterval(pollTimer)
          } else if (statusResp.status === 'failed') {
            ElMessage.error(`智能核算失败: ${statusResp.detail || '未知缺陷'}`)
            analyzing.value = false
            clearInterval(pollTimer)
          }
        } catch (err) {
          ElMessage.error('查询状态中发生网络错误')
          analyzing.value = false
          clearInterval(pollTimer)
        }
      }, 2000)
    } else {
      ElMessage.error('解析接口响应异常')
      analyzing.value = false
    }
  } catch (err) {
    ElMessage.error('智能核价失败，请检查配置或稍后再试。')
    analyzing.value = false
  }
}
</script>

<style scoped>
.upload-area :deep(.el-upload-dragger) {
  padding: 24px;
  background-color: #f8fafc;
}
</style>
