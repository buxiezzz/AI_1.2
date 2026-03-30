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

        <!-- 🚀 缺失项警告同步面板 -->
        <div v-if="result && result.missing_items && (result.missing_items.materials?.length || result.missing_items.machining?.length || result.missing_items.outsource?.length)" class="mt-4 p-3 bg-amber-50 rounded-lg border border-amber-200 flex-shrink-0">
          <div class="flex items-start gap-1 text-xs text-amber-700">
            <el-icon class="text-base text-amber-500 mt-0.5"><Warning /></el-icon>
            <div>
              <div class="font-bold mb-1">系统缺少以下核价项目 (价格为默认值)：</div>
              <div class="flex flex-wrap gap-1">
                <el-tag v-for="m in result.missing_items.materials" :key="m.name" size="small" type="danger">
                  配材: {{ m.name }} <el-icon class="ml-1 cursor-pointer text-base text-red-600 hover:scale-125 transition-all" title="添加到系统" @click.stop="addSingle('materials', m)"><CirclePlusFilled /></el-icon>
                </el-tag>
                <el-tag v-for="m in result.missing_items.machining" :key="m.name" size="small" type="danger">
                  工序: {{ m.name }} <el-icon class="ml-1 cursor-pointer text-base text-red-600 hover:scale-125 transition-all" title="添加到系统" @click.stop="addSingle('machining', m)"><CirclePlusFilled /></el-icon>
                </el-tag>
                <el-tag v-for="m in result.missing_items.outsource" :key="m.name" size="small" type="danger">
                  外服: {{ m.name }} <el-icon class="ml-1 cursor-pointer text-base text-red-600 hover:scale-125 transition-all" title="添加到系统" @click.stop="addSingle('outsource', m)"><CirclePlusFilled /></el-icon>
                </el-tag>
              </div>
            </div>
          </div>
          <div class="mt-3">
            <el-button type="warning" size="small" class="w-full" plain @click="handleAddMissing">确认添加到系统</el-button>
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
          <div class="flex justify-end mt-4 gap-2">
            <el-button type="success" :loading="calculating" @click="handleRecalculate">🧮 重新计算</el-button>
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
                <el-table :data="[{ spec: result._detail.material_spec, weight: result._detail.weight, rate: result._detail.mat_rate_num, cost: result._detail.raw_material_cost }]" size="small" border stripe class="rounded overflow-hidden">
                  <el-table-column prop="spec" label="材质牌号" />
                  <el-table-column label="估算重量" width="85" align="center">
                    <template #default>
                      <el-input-number v-model="result._detail.weight_num" :controls="false" size="small" class="w-full" />
                    </template>
                  </el-table-column>
                  <el-table-column label="单耗(/kg)" width="95" align="center">
                    <template #default>
                      <el-input-number v-model="result._detail.mat_rate_num" :controls="false" size="small" class="w-full" />
                    </template>
                  </el-table-column>
                  <el-table-column label="小计" width="80" align="right">
                    <template #default>¥ {{ (parseFloat(result._detail.weight_num) * result._detail.mat_rate_num || 0).toFixed(2) }}</template>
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
                  <el-table-column label="工时(h)" width="85" align="center">
                    <template #default="scope">
                      <el-input-number v-model="scope.row.hours" :controls="false" size="small" class="w-full" />
                    </template>
                  </el-table-column>
                  <el-table-column label="单价(/h)" width="85" align="center">
                    <template #default="scope">
                      <el-input-number v-model="scope.row.rate" :controls="false" size="small" class="w-full" />
                    </template>
                  </el-table-column>
                  <el-table-column label="小计" width="80" align="right">
                    <template #default="scope">¥ {{ (scope.row.hours * scope.row.rate || 0).toFixed(2) }}</template>
                  </el-table-column>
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
                  <el-table-column label="用量" width="85" align="center">
                    <template #default="scope">
                      <el-input-number v-model="scope.row.kg" :controls="false" size="small" class="w-full" />
                    </template>
                  </el-table-column>
                  <el-table-column label="单价/kg" width="85" align="center">
                    <template #default="scope">
                      <el-input-number v-model="scope.row.rate" :controls="false" size="small" class="w-full" />
                    </template>
                  </el-table-column>
                  <el-table-column label="小计" width="80" align="right">
                    <template #default="scope">¥ {{ (scope.row.kg * scope.row.rate || 0).toFixed(2) }}</template>
                  </el-table-column>
                </el-table>
                <div v-else class="text-xs text-slate-400 text-center py-2">无表面处理/热处理杂项</div>
                <div class="text-right mt-1.5 text-xs font-bold text-red-600">外加工合计: ¥ {{ result._detail.surface_cost?.toFixed(2) }}</div>
              </div>

              <!-- 4. 钣金与特殊工序费 (含税) -->
              <div v-if="result._detail.sheet_metal_cost || result._detail.special_process_cost" class="bg-slate-50/80 p-3 rounded-lg border border-slate-100">
                <div class="text-xs font-bold text-slate-500 mb-2 flex items-center gap-1">
                  <span>🔨 其他杂费（含税）</span>
                </div>
                <div class="space-y-1.5 text-xs text-slate-600 px-1">
                  <div v-if="result._detail.sheet_metal_cost" class="flex justify-between items-center">
                    <span class="flex items-center gap-1">🛠️ 钣金加工费</span>
                    <div class="flex items-center gap-1">
                      <el-input-number v-model="result._detail.sheet_metal_cost" :controls="false" size="small" class="w-16" />
                      <span class="font-bold text-slate-800">元</span>
                    </div>
                  </div>
                  <div v-if="result._detail.special_process_cost" class="flex justify-between items-center">
                    <span class="flex items-center gap-1">🔬 特殊工序费</span>
                    <div class="flex items-center gap-1">
                      <el-input-number v-model="result._detail.special_process_cost" :controls="false" size="small" class="w-16" />
                      <span class="font-bold text-slate-800">元</span>
                    </div>
                  </div>
                </div>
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
import { UploadFilled, Warning, CirclePlusFilled } from '@element-plus/icons-vue'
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
            if (data._detail) {
              data._detail.mat_rate_num = parseFloat(data._detail.mat_rate?.replace('元/kg', '') || '0')
              data._detail.weight_num = parseFloat(data._detail.weight?.replace('kg', '') || '0')
            }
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

const calculating = ref(false)

const handleAddMissing = async () => {
  if (!result.value || !result.value.missing_items) return
  try {
    await request.post('/rates/batch_add', result.value.missing_items)
    ElMessage.success('已将缺失项同步至系统率表库！')
    result.value.missing_items = { materials: [], machining: [], outsource: [] }
  } catch (err) {
    ElMessage.error('同步失败，请检查网络或后端日志')
  }
}

const addSingle = async (type: string, item: any) => {
  if (!result.value || !result.value.missing_items) return
  try {
    const payload: any = { materials: [], machining: [], outsource: [] }
    payload[type].push(item)
    await request.post('/rates/batch_add', payload)
    ElMessage.success(`单个项目 [${item.name}] 已成功同步到库！`)
    // 从 missing_items 列表中剔除该项
    if (result.value.missing_items[type]) {
      result.value.missing_items[type] = result.value.missing_items[type].filter((x: any) => x.name !== item.name)
    }
  } catch (err) {
    ElMessage.error('单项同步失败')
  }
}

const handleRecalculate = async () => {
  if (!result.value) return
  calculating.value = true
  try {
    result.value.quantity = form.quantity
    if (result.value._detail) {
      result.value._detail.mat_rate = `${result.value._detail.mat_rate_num || 0} 元/kg`
      result.value._detail.weight = `${result.value._detail.weight_num || 0} kg`
    }
    const resp = await request.post('/pricing/recalculate', result.value) as any
    if (resp.status === 'success') {
      const data = resp.result
      if (data._detail) {
        data._detail.mat_rate_num = parseFloat(data._detail.mat_rate?.replace('元/kg', '') || '0')
      }
      result.value = data
      ElMessage.success('重新计算成功！')
    } else {
      ElMessage.error(resp.detail || '重新计算异常')
    }
  } catch (err) {
    ElMessage.error('重新计算失败')
  } finally {
    calculating.value = false
  }
}
</script>

<style scoped>
.upload-area :deep(.el-upload-dragger) {
  padding: 24px;
  background-color: #f8fafc;
}
</style>
