<template>
  <div class="space-y-4">
    <el-card class="border-none shadow-sm" body-class="p-6">
      <div class="font-bold text-slate-800 mb-2">📤 批量上传图纸</div>
      <el-upload
        class="upload-area"
        drag
        action="#"
        multiple
        :auto-upload="false"
        :on-change="handleFilesChange"
        :show-file-list="false"
      >
        <el-icon class="text-4xl text-slate-400 mb-1"><UploadFilled /></el-icon>
        <div class="el-upload__text">
          支持多选文件拖拽至此处，或 <em class="text-blue-500">点击选择</em>
        </div>
      </el-upload>
    </el-card>

    <div v-if="taskQueue.length > 0" class="space-y-4">
      
      <!-- 控制台 -->
      <div class="flex justify-between items-center bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
        <div class="text-slate-600 text-sm">
          待处理队列 (共 {{ taskQueue.length }} 张)
        </div>
        <div class="flex items-center gap-2">
          <el-button type="primary" :loading="batchRunning" @click="startBatchAnalyze">
            🚀 开始批量核算
          </el-button>
          <el-button type="info" plain :disabled="batchRunning" @click="clearQueue">🗑️ 清空队列</el-button>
        </div>
      </div>

      <!-- 进度网格 -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
        <el-card v-for="(task, index) in taskQueue" :key="index" class="border-none shadow-sm" body-class="p-3">
          <div class="flex items-center justify-between">
            <span class="text-xs font-medium truncate max-w-[120px] text-slate-600" :title="task.file.name">
              {{ task.file.name }}
            </span>
            <el-tag :type="task.status === 'success' ? 'success' : task.status === 'error' ? 'danger' : 'warning'" size="small">
              {{ task.status === 'success' ? '✅' : task.status === 'error' ? '❌' : '⏳' }}
            </el-tag>
          </div>
          <el-progress :percentage="task.progress" :status="task.status === 'success' ? 'success' : task.status === 'error' ? 'exception' : ''" :show-text="false" class="mt-2" />
        </el-card>
      </div>

      <!-- 汇总卡片 -->
      <el-card v-if="results.length > 0" class="border-none shadow-sm" header="📊 BOM 核算汇总表">
        <!-- 统计面板 -->
        <div class="grid grid-cols-4 gap-4 mb-4">
          <div class="bg-slate-50 p-3 rounded-lg text-center">
            <div class="text-xs text-slate-400">总件数</div>
            <div class="text-slate-800 font-bold mt-1">{{ results.length }}</div>
          </div>
          <div class="bg-slate-50 p-3 rounded-lg text-center">
            <div class="text-xs text-slate-400">合计总价</div>
            <div class="text-red-500 font-bold mt-1">¥ {{ totalSum.toFixed(2) }}</div>
          </div>
          <div class="col-span-2 flex items-center justify-end gap-2">
            <el-button type="success" icon="Download" @click="exportBom">📥 导出 BOM (Excel)</el-button>
            <el-button type="primary" icon="Memo" @click="exportDetails">📑 导出明细 (Excel)</el-button>
          </div>
        </div>

        <!-- 汇总表格 -->
        <el-table :data="results" border stripe class="rounded-lg">
          <el-table-column prop="file_name" label="图纸" />
          <el-table-column prop="part_name" label="零件" />
          <el-table-column prop="material" label="材质" />
          <el-table-column prop="quantity" label="数量" width="80" align="center" />
          <el-table-column prop="unit_price" label="单价" width="100">
            <template #default="scope">¥ {{ scope.row.unit_price?.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="total_price" label="小计" width="100">
            <template #default="scope">¥ {{ scope.row.total_price?.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="90" align="center">
            <template #default="scope">
              <el-button link type="primary" @click="viewDetail(scope.row)">明细</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

    </div>

    <!-- 批量单项明细弹窗 -->
    <el-dialog title="💡 零件核价明细" v-model="detailVisible" width="580px">
      <div v-if="selectedRow" class="space-y-4">
        <div class="border-b border-slate-100 pb-2">
          <h2 class="text-base font-bold text-slate-800">{{ selectedRow.part_name || '未命名零件' }}</h2>
        </div>

        <!-- 🚀 缺失项警告同步面板 -->
        <div v-if="selectedRow.missing_items && (selectedRow.missing_items.materials?.length || selectedRow.missing_items.machining?.length || selectedRow.missing_items.outsource?.length)" class="p-3 bg-amber-50 rounded-lg border border-amber-200 flex items-center justify-between">
          <div class="flex items-center gap-1 text-xs text-amber-700 flex-wrap flex-1">
            <span>系统缺少以下项目(价格为默认值)：</span>
            <el-tag v-for="m in selectedRow.missing_items.materials" :key="m.name" size="small" type="danger" class="mr-1 mt-1">
              配材: {{ m.name }} <el-icon class="ml-1 cursor-pointer text-base text-red-600 hover:scale-125 transition-all" title="添加到系统" @click.stop="addSingleRow('materials', m)"><CirclePlusFilled /></el-icon>
            </el-tag>
            <el-tag v-for="m in selectedRow.missing_items.machining" :key="m.name" size="small" type="danger" class="mr-1 mt-1">
              工序: {{ m.name }} <el-icon class="ml-1 cursor-pointer text-base text-red-600 hover:scale-125 transition-all" title="添加到系统" @click.stop="addSingleRow('machining', m)"><CirclePlusFilled /></el-icon>
            </el-tag>
            <el-tag v-for="m in selectedRow.missing_items.outsource" :key="m.name" size="small" type="danger" class="mr-1 mt-1">
              外服: {{ m.name }} <el-icon class="ml-1 cursor-pointer text-base text-red-600 hover:scale-125 transition-all" title="添加到系统" @click.stop="addSingleRow('outsource', m)"><CirclePlusFilled /></el-icon>
            </el-tag>
          </div>
          <el-button type="warning" size="small" plain @click="handleAddMissingRow" class="ml-2 flex-shrink-0">添加到系统</el-button>
        </div>

        <!-- 详细二级分解明细 (平铺展示) -->
        <div v-if="selectedRow._detail">
          <div class="space-y-4">
            
            <!-- 1. 材料费 -->
            <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
              <div class="text-xs font-bold text-slate-500 mb-1">📦 材料费明细</div>
              <el-table :data="[{ spec: selectedRow._detail.material_spec, weight: selectedRow._detail.weight, rate: selectedRow._detail.mat_rate_num, cost: selectedRow._detail.raw_material_cost }]" size="small" border stripe class="rounded overflow-hidden">
                <el-table-column prop="spec" label="材质牌号" />
                <el-table-column label="估算重量" width="85" align="center">
                  <template #default>
                    <el-input-number v-model="selectedRow._detail.weight_num" :controls="false" size="small" class="w-full" />
                  </template>
                </el-table-column>
                <el-table-column label="单耗(/kg)" width="85" align="center">
                  <template #default>
                    <el-input-number v-model="selectedRow._detail.mat_rate_num" :controls="false" size="small" class="w-full" />
                  </template>
                </el-table-column>
                <el-table-column label="小计" width="80" align="right">
                  <template #default>¥ {{ (parseFloat(selectedRow._detail.weight_num) * selectedRow._detail.mat_rate_num || 0).toFixed(2) }}</template>
                </el-table-column>
              </el-table>
            </div>

            <!-- 2. 加工费 -->
            <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
              <div class="text-xs font-bold text-slate-500 mb-1">⚙️ 加工费明细</div>
              <el-table :data="selectedRow._detail.machining_breakdown" size="small" border stripe class="rounded overflow-hidden">
                <el-table-column prop="station" label="工序" />
                <el-table-column label="工时(h)" width="70" align="center">
                  <template #default="scope">
                    <el-input-number v-model="scope.row.hours" :controls="false" size="small" class="w-full" />
                  </template>
                </el-table-column>
                <el-table-column label="工费(/h)" width="70" align="center">
                  <template #default="scope">
                    <el-input-number v-model="scope.row.rate" :controls="false" size="small" class="w-full" />
                  </template>
                </el-table-column>
                <el-table-column label="小计" width="80" align="right">
                  <template #default="scope">¥ {{ (scope.row.hours * scope.row.rate || 0).toFixed(2) }}</template>
                </el-table-column>
              </el-table>
              <div class="text-right mt-1.5 text-xs font-bold text-orange-600">加工费合计: ¥ {{ selectedRow._detail.machining_cost?.toFixed(2) }}</div>
            </div>

            <!-- 3. 外加工 -->
            <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
              <div class="text-xs font-bold text-slate-500 mb-1">🎨 表面处理/热处理明细</div>
              <el-table :data="selectedRow._detail.surf_breakdown" size="small" border stripe class="rounded overflow-hidden" v-if="selectedRow._detail.surf_breakdown?.length">
                <el-table-column prop="name" label="处理项" />
                <el-table-column label="用量" width="85" align="center">
                  <template #default="scope">
                    <el-input-number v-model="scope.row.kg" :controls="false" size="small" class="w-full" />
                  </template>
                </el-table-column>
                <el-table-column label="单价(/kg)" width="85" align="center">
                  <template #default="scope">
                    <el-input-number v-model="scope.row.rate" :controls="false" size="small" class="w-full" />
                  </template>
                </el-table-column>
                <el-table-column label="小计" width="80" align="right">
                  <template #default="scope">¥ {{ (scope.row.kg * scope.row.rate || 0).toFixed(2) }}</template>
                </el-table-column>
              </el-table>
              <div v-else class="text-xs text-slate-400 text-center py-2">无表面处理杂项</div>
              <div class="text-right mt-1.5 text-xs font-bold text-red-600">外加工合计: ¥ {{ selectedRow._detail.surface_cost?.toFixed(2) }}</div>
            </div>

          </div>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button type="success" size="small" @click="handleRecalculateRow">🧮 重新计算</el-button>
          <el-button @click="detailVisible = false" size="small">关闭</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { UploadFilled, CirclePlusFilled } from '@element-plus/icons-vue'
import request from '../utils/request'
import { ElMessage } from 'element-plus'

interface Task {
  file: File
  status: 'pending' | 'running' | 'success' | 'error'
  progress: number
  result?: any
  task_id?: string // 🚀 记录异步任务ID
}

const taskQueue = ref<Task[]>([])
const batchRunning = ref(false)
const detailVisible = ref(false)
const selectedRow = ref<any>(null)

let analyzeTimer: any = null

const results = computed(() => 
  taskQueue.value.filter(t => t.status === 'success' && t.result).map(t => t.result)
)

const totalSum = computed(() => 
  results.value.reduce((acc, curr: any) => acc + (curr.total_price || 0), 0)
)

const handleFilesChange = (uploadFile: any) => {
  const exists = taskQueue.value.find(t => t.file.name === uploadFile.raw.name && t.file.size === uploadFile.raw.size)
  if (!exists) {
    taskQueue.value.push({
      file: uploadFile.raw,
      status: 'pending',
      progress: 0
    })
  }

  if (analyzeTimer) clearTimeout(analyzeTimer)
  analyzeTimer = setTimeout(() => {
    if (!batchRunning.value) {
      startBatchAnalyze()
    }
  }, 300)
}

const clearQueue = () => {
  taskQueue.value = []
}

const viewDetail = (row: any) => {
  selectedRow.value = row
  detailVisible.value = true
}

// 🚀 新增：轮询单个异步任务状态
const pollStatus = (task: Task) => {
  if (!task.task_id) return

  const timer = setInterval(async () => {
    try {
      const resp = await request.get(`/pricing/status/${task.task_id}`) as any
      
      if (resp.status === 'success') {
        const resData = resp.result
        if (resData._detail) {
          resData._detail.mat_rate_num = parseFloat(resData._detail.mat_rate?.replace('元/kg', '') || '0')
          resData._detail.weight_num = parseFloat(resData._detail.weight?.replace('kg', '') || '0')
        }
        task.result = resData
        task.status = 'success'
        task.progress = 100
        clearInterval(timer)
        checkAllFinished()
      } else if (resp.status === 'failed') {
        task.status = 'error'
        task.progress = 100
        clearInterval(timer)
        checkAllFinished()
      } else {
        // 持续处理中，平滑提升进度条
        if (task.progress < 95) {
          task.progress += 3
        }
      }
    } catch (err) {
      task.status = 'error'
      task.progress = 100
      clearInterval(timer)
      checkAllFinished()
    }
  }, 2000)
}

// 🚀 新增：检查是否所有任务都已到达终态
const checkAllFinished = () => {
  const allDone = taskQueue.value.every(t => t.status === 'success' || t.status === 'error')
  if (allDone) {
    batchRunning.value = false
    ElMessage.success('批量核准流水线处理完成')
  }
}

// 🚀 重构：并发触发异步，不再串行阻塞
const startBatchAnalyze = async () => {
  batchRunning.value = true
  
  taskQueue.value.forEach(async (task) => {
    if (task.status === 'success') return
    
    task.status = 'running'
    task.progress = 10
    
    const formData = new FormData()
    formData.append('file', task.file)
    
    try {
      const resp = await request.post('/pricing/analyze', formData) as any
      if (resp.status === 'processing' && resp.task_id) {
        task.task_id = resp.task_id
        task.progress = 30
        pollStatus(task)
      } else {
        task.status = 'error'
        task.progress = 100
        checkAllFinished()
      }
    } catch (err) {
      task.status = 'error'
      task.progress = 100
      checkAllFinished()
    }
  })
}

const exportBom = async () => {
  if (results.value.length === 0) return
  
  try {
    const response = await request.post('/pricing/export_bom', results.value, { responseType: 'blob' })
    const url = window.URL.createObjectURL(response as unknown as Blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', 'BOM_核价汇总.xlsx')
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  } catch (err) {
    ElMessage.error('导出 Excel 失败')
  }
}

const exportDetails = async () => {
  if (results.value.length === 0) return
  
  try {
    const response = await request.post('/pricing/export_details', results.value, { responseType: 'blob' })
    const url = window.URL.createObjectURL(response as unknown as Blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', '零件核价明细汇总.xlsx')
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  } catch (err) {
    ElMessage.error('导出明细 Excel 失败')
  }
}

const handleAddMissingRow = async () => {
  if (!selectedRow.value || !selectedRow.value.missing_items) return
  try {
    await request.post('/rates/batch_add', selectedRow.value.missing_items)
    ElMessage.success('已将缺失项同步至系统率表库！')
    selectedRow.value.missing_items = { materials: [], machining: [], outsource: [] }
  } catch (err) {
    ElMessage.error('同步失败')
  }
}

const addSingleRow = async (type: string, item: any) => {
  if (!selectedRow.value || !selectedRow.value.missing_items) return
  try {
    const payload: any = { materials: [], machining: [], outsource: [] }
    payload[type].push(item)
    await request.post('/rates/batch_add', payload)
    ElMessage.success(`项目 [${item.name}] 已单项补充入库！`)
    if (selectedRow.value.missing_items[type]) {
      selectedRow.value.missing_items[type] = selectedRow.value.missing_items[type].filter((x: any) => x.name !== item.name)
    }
  } catch (err) {
    ElMessage.error('单项同步失败')
  }
}

const handleRecalculateRow = async () => {
  if (!selectedRow.value) return
  try {
    if (selectedRow.value._detail) {
      selectedRow.value._detail.mat_rate = `${selectedRow.value._detail.mat_rate_num || 0} 元/kg`
      selectedRow.value._detail.weight = `${selectedRow.value._detail.weight_num || 0} kg`
    }
    const resp = await request.post('/pricing/recalculate', selectedRow.value) as any
    if (resp.status === 'success') {
      const data = resp.result
      if (data._detail) {
        data._detail.mat_rate_num = parseFloat(data._detail.mat_rate?.replace('元/kg', '') || '0')
      }
      selectedRow.value = data
      // 同步到 taskQueue 中，触发表格更新
      const tIdx = taskQueue.value.findIndex(t => t.result && t.result.file_name === data.file_name)
      if (tIdx > -1) {
        taskQueue.value[tIdx].result = data
      }
      ElMessage.success('重新计算成功！')
    } else {
      ElMessage.error(resp.detail || '计算异常')
    }
  } catch (err) {
    ElMessage.error('计算失败')
  }
}
</script>

<style scoped>
.upload-area :deep(.el-upload-dragger) {
  padding: 24px;
  background-color: #f8fafc;
}
</style>
