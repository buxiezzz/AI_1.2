<template>
  <div class="space-y-4">
    <el-card class="border-none shadow-sm" body-class="p-4">
      <!-- 顶部过滤 -->
      <div class="flex flex-wrap items-center gap-2 mb-4">
        <el-input v-model="searchQuery" placeholder="搜索图纸或零件..." class="max-w-xs" prefix-icon="Search" clearable />
        <el-date-picker
          v-model="startDate"
          type="date"
          placeholder="开始日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          class="!w-[140px]"
          clearable
        />
        <el-date-picker
          v-model="endDate"
          type="date"
          placeholder="结束日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          class="!w-[140px]"
          clearable
        />
        <!-- 新增搜索按钮 -->
        <el-button type="primary" icon="Search" @click="handleSearch">搜索</el-button>
        
        <el-checkbox v-model="showArchivedOnly" @change="fetchHistory" class="ml-4">只看已归档记录</el-checkbox>
        <el-button type="warning" icon="FolderChecked" :disabled="selectedIds.length === 0" @click="handleBatchArchive" class="ml-2">批量归档</el-button>
        <el-button type="success" icon="Memo" :disabled="selectedIds.length === 0" @click="handleBatchExport" class="ml-2">📑 导出选中明细</el-button>

        <el-button type="info" icon="Refresh" @click="fetchHistory" class="ml-auto">刷新</el-button>
      </div>

      <!-- 表格 -->
      <el-table :data="filteredHistory" border stripe class="rounded-lg overflow-hidden" v-loading="loading" @selection-change="handleSelectionChange">
        <el-table-column type="selection" width="45" align="center" />
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="created_at" label="核价时间" width="180">
          <template #default="scope">
            {{ formatTime(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="file_name" label="图纸文件名">
          <template #default="scope">
            <div class="flex items-center gap-2">
              <span>{{ scope.row.file_name }}</span>
              <el-tag v-if="scope.row.archived" type="info" size="small" effect="plain">已归档</el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="part_name" label="零件名称" />
        <el-table-column prop="material" label="材质" width="120" />
        <el-table-column prop="quantity" label="数量" width="80" align="center" />
        <el-table-column prop="unit_price" label="单价" width="120">
          <template #default="scope">¥ {{ scope.row.unit_price?.toFixed(2) }}</template>
        </el-table-column>
        <el-table-column prop="total_price" label="总计" width="120">
          <template #default="scope">
            <span class="font-bold text-slate-800">¥ {{ scope.row.total_price?.toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" align="center">
          <template #default="scope">
            <el-button link type="primary" @click="viewDetail(scope.row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 详情弹窗 -->
    <el-dialog title="💡 核价明细卡片" v-model="detailVisible" width="600px">
      <div v-if="selectedRow" class="space-y-4">
        <div class="border-b border-slate-100 pb-2">
          <h2 class="text-lg font-bold text-slate-800">{{ selectedRow.part_name || '未命名零件' }}</h2>
          <span class="text-xs text-slate-400">核价时间：{{ formatTime(selectedRow.created_at) }}</span>
        </div>

        <!-- 价格大字 -->
        <div class="grid grid-cols-3 gap-4">
          <div class="bg-slate-50 p-3 rounded-lg text-center">
            <div class="text-xs text-slate-400">单价</div>
            <div class="text-red-500 font-bold mt-1">¥ {{ selectedRow.unit_price?.toFixed(2) }}</div>
          </div>
          <div class="bg-slate-50 p-3 rounded-lg text-center">
            <div class="text-xs text-slate-400">数量</div>
            <div class="text-slate-700 font-bold mt-1">{{ selectedRow.quantity }}</div>
          </div>
          <div class="bg-slate-50 p-3 rounded-lg text-center">
            <div class="text-xs text-slate-400">总计</div>
            <div class="text-slate-800 font-bold mt-1">¥ {{ selectedRow.total_price?.toFixed(2) }}</div>
          </div>
        </div>

        <!-- 详细细分 (平铺展示) -->
        <div class="mt-4" v-if="parsedDetail">
          <div class="text-sm font-bold text-slate-700 mb-2">💰 费用明细核算清单</div>
          <div class="space-y-4">
            
            <!-- 1. 材料 -->
            <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
              <div class="text-xs font-bold text-slate-500 mb-1">📦 材料费明细</div>
              <el-table :data="[{ spec: parsedDetail.material_spec, weight: parsedDetail.weight, rate: parsedDetail.mat_rate, cost: parsedDetail.raw_material_cost }]" size="small" border stripe class="rounded overflow-hidden">
                <el-table-column prop="spec" label="材质牌号" />
                <el-table-column prop="weight" label="估算重量" width="75" align="center" />
                <el-table-column prop="rate" label="单耗(/kg)" width="80" align="center" />
                <el-table-column prop="cost" label="小计" width="80" align="right">
                  <template #default="scope">¥ {{ scope.row.cost?.toFixed(2) }}</template>
                </el-table-column>
              </el-table>
            </div>

            <!-- 2. 加工 -->
            <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
              <div class="text-xs font-bold text-slate-500 mb-1">⚙️ 加工费明细</div>
              <el-table :data="parsedDetail.machining_breakdown" size="small" border stripe class="rounded overflow-hidden">
                <el-table-column prop="station" label="工序名称" />
                <el-table-column prop="hours" label="工时(h)" width="60" align="center" />
                <el-table-column prop="rate" label="工费(/h)" width="70" align="center" />
                <el-table-column prop="cost" label="小计" width="80" align="right" />
              </el-table>
              <div class="text-right mt-1.5 text-xs font-bold text-orange-600">加工费合计: ¥ {{ parsedDetail.machining_cost?.toFixed(2) }}</div>
            </div>

            <!-- 3. 外加工 -->
            <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
              <div class="text-xs font-bold text-slate-500 mb-1">🎨 表面处理/热处理明细</div>
              <el-table :data="parsedDetail.surf_breakdown" size="small" border stripe class="rounded overflow-hidden" v-if="parsedDetail.surf_breakdown?.length">
                <el-table-column prop="name" label="处理项" />
                <el-table-column prop="kg" label="用量" width="60" align="center" />
                <el-table-column prop="rate" label="单价(/kg)" width="75" align="center" />
                <el-table-column prop="cost" label="小计" width="80" align="right" />
              </el-table>
              <div v-else class="text-xs text-slate-400 text-center py-2">无表面处理杂项</div>
              <div class="text-right mt-1.5 text-xs font-bold text-red-600">外加工合计: ¥ {{ parsedDetail.surface_cost?.toFixed(2) }}</div>
            </div>

          </div>
        </div>

        <div class="text-xs text-slate-400 mt-2" v-if="selectedRow.notes">
          📝 备注：{{ selectedRow.notes }}
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import request from '../utils/request'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const historyList = ref<any[]>([])
const searchQuery = ref('')
const startDate = ref<string | null>(null)
const endDate = ref<string | null>(null)
const showArchivedOnly = ref(false)
const selectedIds = ref<number[]>([])

// 触发式缓存参数
const appliedQuery = ref('')
const appliedStartDate = ref<string | null>(null)
const appliedEndDate = ref<string | null>(null)

const detailVisible = ref(false)
const selectedRow = ref<any>(null)

const fetchHistory = async () => {
  loading.value = true
  try {
    // 🚀 向后端传递 show_archived_only 查询参
    const data = await request.get('/history', { params: { show_archived_only: showArchivedOnly.value } }) as any[]
    historyList.value = data
  } catch (err) {
    ElMessage.error('加载历史记录失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  appliedQuery.value = searchQuery.value
  appliedStartDate.value = startDate.value
  appliedEndDate.value = endDate.value
}

const filteredHistory = computed(() => 
  historyList.value.filter(h => {
    // 1. 文本过滤
    const matchText = !appliedQuery.value || 
      (h.file_name && h.file_name.toLowerCase().includes(appliedQuery.value.toLowerCase())) ||
      (h.part_name && h.part_name.toLowerCase().includes(appliedQuery.value.toLowerCase()))

    // 2. 日期过滤
    let matchDate = true
    const start = appliedStartDate.value ? new Date(appliedStartDate.value + ' 00:00:00').getTime() : null
    const end = appliedEndDate.value ? new Date(appliedEndDate.value + ' 23:59:59').getTime() : null
    const itemTime = new Date(h.created_at).getTime()

    if (start && end) {
      matchDate = itemTime >= start && itemTime <= end
    } else if (start) {
      matchDate = itemTime >= start
    } else if (end) {
      matchDate = itemTime <= end
    }
    
    return matchText && matchDate
  })
)

const viewDetail = (row: any) => {
  selectedRow.value = row
  detailVisible.value = true
}

const parsedDetail = computed(() => {
  if (!selectedRow.value || !selectedRow.value.raw_json) return null
  try {
    const fullObj = JSON.parse(selectedRow.value.raw_json)
    return fullObj._detail || {}
  } catch (e) {
    return null
  }
})

const formatTime = (timeStr: string) => {
  if (!timeStr) return '-'
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN', { hour12: false })
}

const handleSelectionChange = (selection: any[]) => {
  selectedIds.value = selection.map(item => item.id)
}

// 移除单项归档方法，完全使用选框+批量归档

const handleBatchArchive = async () => {
  if (selectedIds.value.length === 0) return
  try {
    await request.post('/history/archive', selectedIds.value)
    ElMessage.success(`成功归档 ${selectedIds.value.length} 条记录`)
    selectedIds.value = [] // 清空
    fetchHistory()
  } catch (err) {
    ElMessage.error('批量归档失败')
  }
}

const handleBatchExport = async () => {
  if (selectedIds.value.length === 0) return
  
  try {
    // 1. 从数据源中提取选中项的原始 JSON 数据
    const exportData = historyList.value
      .filter(h => selectedIds.value.includes(h.id))
      .map(h => {
        try {
          const parsed = JSON.parse(h.raw_json)
          // 只有包含 _detail 的记录才是有意义的明细记录
          if (parsed && typeof parsed === 'object') {
            return parsed
          }
          return null
        } catch (e) {
          return null
        }
      })
      .filter(d => d !== null)

    if (exportData.length === 0) {
      ElMessage.warning('选中的记录中不包含明细数据（可能是旧版本记录）')
      return
    }

    // 2. 调用后端通用明细导出接口
    const response = await request.post('/pricing/export_details', exportData, { responseType: 'blob' })
    const url = window.URL.createObjectURL(response as unknown as Blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', '历史核价明细汇总.xlsx')
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    ElMessage.success('历史明细导出成功！')
  } catch (err) {
    ElMessage.error('导出历史明细失败')
  }
}

onMounted(() => {
  fetchHistory()
})
</script>
