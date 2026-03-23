<template>
  <div class="space-y-4">
    <el-card class="border-none shadow-sm" body-class="p-4">
      <el-tabs v-model="activeTab" @tab-change="fetchData">
        <!-- 1. 材料库 -->
        <el-tab-pane label="🔩 材料价格库" name="materials">
          <div class="flex flex-wrap items-center gap-2 mb-4 mt-2">
            <el-input v-model="searchQuery" placeholder="搜索材料名称..." class="max-w-xs" prefix-icon="Search" clearable />
            <el-button @click="downloadTemplate" icon="Download">模板下载</el-button>
            <el-upload action="#" :before-upload="handleImport" :show-file-list="false" accept=".xlsx,.xls" class="inline-block">
              <el-button icon="Upload">导入</el-button>
            </el-upload>
            <el-button @click="handleExport" icon="Download">导出</el-button>
            <el-button type="primary" icon="Plus" @click="openAddDialog">新增材料</el-button>
            <el-button type="danger" plain icon="Delete" :disabled="selectedIds.length === 0" @click="handleBatchDelete">批量删除</el-button>
          </div>
          <el-table :data="filteredMaterials" border stripe class="rounded-lg overflow-hidden" v-loading="loading" @selection-change="handleSelectionChange">
            <el-table-column type="selection" width="50" align="center" />
            <el-table-column type="index" label="序号" width="65" align="center" />
            <el-table-column prop="name" label="材料名称" sortable />
            <el-table-column prop="spec" label="规格/牌号" sortable />
            <el-table-column prop="unit" label="单位" width="100" sortable />
            <el-table-column prop="price" label="单价(元)" width="120" sortable>
              <template #default="scope">¥ {{ scope.row.price.toFixed(2) }}</template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="170" sortable>
              <template #default="scope">
                <span class="text-gray-400 text-xs">
                  {{ scope.row.created_at ? new Date(scope.row.created_at).toLocaleString('zh-CN', {hour12:false}) : '-' }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="100" align="center">
              <template #default="scope">
                <el-button link type="primary" @click="handleEdit(scope.row)">编辑</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- 2. 工时库 -->
        <el-tab-pane label="⏱️ 加工工时库" name="machining">
          <div class="flex flex-wrap items-center gap-2 mb-4 mt-2">
            <el-input v-model="searchQuery" placeholder="搜索工序..." class="max-w-xs" prefix-icon="Search" clearable />
            <el-button @click="downloadTemplate" icon="Download">模板下载</el-button>
            <el-upload action="#" :before-upload="handleImport" :show-file-list="false" accept=".xlsx,.xls" class="inline-block">
              <el-button icon="Upload">导入</el-button>
            </el-upload>
            <el-button @click="handleExport" icon="Download">导出</el-button>
            <el-button type="primary" icon="Plus" @click="openAddDialog">新增工时项</el-button>
            <el-button type="danger" plain icon="Delete" :disabled="selectedIds.length === 0" @click="handleBatchDelete">批量删除</el-button>
          </div>
          <el-table :data="filteredMachining" border stripe class="rounded-lg overflow-hidden" v-loading="loading" @selection-change="handleSelectionChange">
            <el-table-column type="selection" width="50" align="center" />
            <el-table-column type="index" label="序号" width="65" align="center" />
            <el-table-column prop="name" label="工序名称" sortable />
            <el-table-column prop="unit" label="单位" width="120" sortable />
            <el-table-column prop="price" label="单价(元/小时)" width="150" sortable>
              <template #default="scope">¥ {{ scope.row.price.toFixed(2) }}</template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="170" sortable>
              <template #default="scope">
                <span class="text-gray-400 text-xs">
                  {{ scope.row.created_at ? new Date(scope.row.created_at).toLocaleString('zh-CN', {hour12:false}) : '-' }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="100" align="center">
              <template #default="scope">
                <el-button link type="primary" @click="handleEdit(scope.row)">编辑</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- 3. 外加工库 -->
        <el-tab-pane label="🎨 外加工库" name="outsource">
          <div class="flex flex-wrap items-center gap-2 mb-4 mt-2">
            <el-input v-model="searchQuery" placeholder="搜索外加工名称..." class="max-w-xs" prefix-icon="Search" clearable />
            <el-button @click="downloadTemplate" icon="Download">模板下载</el-button>
            <el-upload action="#" :before-upload="handleImport" :show-file-list="false" accept=".xlsx,.xls" class="inline-block">
              <el-button icon="Upload">导入</el-button>
            </el-upload>
            <el-button @click="handleExport" icon="Download">导出</el-button>
            <el-button type="primary" icon="Plus" @click="openAddDialog">新增外加工</el-button>
            <el-button type="danger" plain icon="Delete" :disabled="selectedIds.length === 0" @click="handleBatchDelete">批量删除</el-button>
          </div>
          <el-table :data="filteredOutsource" border stripe class="rounded-lg overflow-hidden" v-loading="loading" @selection-change="handleSelectionChange">
            <el-table-column type="selection" width="50" align="center" />
            <el-table-column type="index" label="序号" width="65" align="center" />
            <el-table-column prop="name" label="工艺/处理名称" sortable />
            <el-table-column prop="unit" label="单位" width="120" sortable />
            <el-table-column prop="price" label="单价(元)" width="150" sortable>
              <template #default="scope">¥ {{ scope.row.price.toFixed(2) }}</template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="170" sortable>
              <template #default="scope">
                <span class="text-gray-400 text-xs">
                  {{ scope.row.created_at ? new Date(scope.row.created_at).toLocaleString('zh-CN', {hour12:false}) : '-' }}
                </span>
              </template>
            </el-table-column>

            <el-table-column label="操作" width="100" align="center">
              <template #default="scope">
                <el-button link type="primary" @click="handleEdit(scope.row)">编辑</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 新增/编辑弹窗 -->
    <el-dialog :title="isEdit ? '编辑项' : '新增项'" v-model="dialogVisible" width="400px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="规格" v-if="activeTab === 'materials'">
          <el-input v-model="form.spec" />
        </el-form-item>
        <el-form-item label="单位">
          <el-input v-model="form.unit" />
        </el-form-item>
        <el-form-item label="单价">
          <el-input-number v-model="form.price" :precision="2" :step="0.5" class="w-full" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="flex justify-between items-center w-full">
          <div>
            <el-button type="danger" plain v-if="isEdit" @click="handleDeleteInDialog">删除该项</el-button>
          </div>
          <div class="flex gap-2">
            <el-button @click="dialogVisible = false">取消</el-button>
            <el-button type="primary" :loading="submitLoading" @click="submitForm">确定</el-button>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import request from '../utils/request'
import { ElMessage, ElMessageBox } from 'element-plus'

const activeTab = ref('materials')
const loading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const submitLoading = ref(false)

const materials = ref<any[]>([])
const machining = ref<any[]>([])
const outsource = ref<any[]>([])
const searchQuery = ref('')
const selectedIds = ref<any[]>([])

const handleSelectionChange = (selection: any[]) => {
  selectedIds.value = selection.map(item => item.id)
}

const handleBatchDelete = () => {
  if (selectedIds.value.length === 0) return
  ElMessageBox.confirm(`确定要批量删除选中的 ${selectedIds.value.length} 个条目吗？`, '警告', {
    type: 'warning',
    confirmButtonText: '确定',
    cancelButtonText: '取消'
  }).then(async () => {
    try {
      loading.value = true
      await request.post('/rates/batch_delete', {
        type: activeTab.value,
        ids: selectedIds.value
      })
      ElMessage.success('批量删除成功')
      selectedIds.value = []
      fetchData()
    } catch (err) {
      ElMessage.error('批量删除失败')
    } finally {
      loading.value = false
    }
  })
}

const form = ref({
  id: null,
  name: '',
  spec: '',
  unit: '',
  price: 0
})

const fetchData = async () => {
  loading.value = true
  selectedIds.value = [] // 切换 Tab 或 刷新 时清空选择
  try {

    if (activeTab.value === 'materials') {
      materials.value = await request.get('/rates/materials') as any
    } else if (activeTab.value === 'machining') {
      machining.value = await request.get('/rates/machining') as any
    } else {
      outsource.value = await request.get('/rates/outsource') as any
    }
  } catch (err) {
    ElMessage.error('加载费率数据失败')
  } finally {
    loading.value = false
  }
}

const filteredMaterials = computed(() => 
  materials.value.filter(m => m.name.toLowerCase().includes(searchQuery.value.toLowerCase()))
)

const filteredMachining = computed(() => 
  machining.value.filter(m => m.name.toLowerCase().includes(searchQuery.value.toLowerCase()))
)

const filteredOutsource = computed(() => 
  outsource.value.filter(m => m.name.toLowerCase().includes(searchQuery.value.toLowerCase()))
)

const openAddDialog = () => {
  isEdit.value = false
  form.value = { id: null, name: '', spec: '', unit: '', price: 0 }
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  isEdit.value = true
  form.value = { ...row }
  dialogVisible.value = true
}

const submitForm = async () => {
  submitLoading.value = true
  try {
    const url = `/rates/${activeTab.value}`
    if (isEdit.value && form.value.id) {
      await request.put(`${url}/${form.value.id}`, form.value)
      ElMessage.success('修改成功')
    } else {
      await request.post(url, form.value)
      ElMessage.success('添加成功')
    }
    dialogVisible.value = false
    fetchData()
  } catch (err) {
    ElMessage.error('提交失败')
  } finally {
    submitLoading.value = false
  }
}

const handleDelete = (id: number) => {
  ElMessageBox.confirm('确定要删除该项吗？', '提示', { type: 'warning' }).then(async () => {
    try {
      await request.delete(`/rates/${activeTab.value}/${id}`)
      ElMessage.success('删除成功')
      fetchData()
    } catch (err) {
      ElMessage.error('删除失败')
    }
  })
}

// --- 弹窗内部删除 ---
const handleDeleteInDialog = () => {
  if (!form.value.id) return
  ElMessageBox.confirm('确定要删除该项吗？', '提示', { type: 'warning' }).then(async () => {
    try {
      await request.delete(`/rates/${activeTab.value}/${form.value.id}`)
      ElMessage.success('删除成功')
      dialogVisible.value = false
      fetchData()
    } catch (err) {
      ElMessage.error('删除失败')
    }
  })
}

onMounted(() => {
  fetchData()
})

// --- 新增导入导出逻辑 ---
const downloadTemplate = async () => {
  try {
    const res = await request.get(`/rates/${activeTab.value}/template`, { responseType: 'blob' }) as any
    const url = window.URL.createObjectURL(new Blob([res]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `${activeTab.value}_模板.xlsx`)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  } catch (err) {
    ElMessage.error('下载模板失败')
  }
}

const handleExport = async () => {
  try {
    const res = await request.get(`/rates/${activeTab.value}/export`, { responseType: 'blob' }) as any
    const url = window.URL.createObjectURL(new Blob([res]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `${activeTab.value}_全量导出.xlsx`)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  } catch (err) {
    ElMessage.error('导出失败')
  }
}

const handleImport = async (file: any) => {
  const formData = new FormData()
  formData.append('file', file)
  try {
    const res = await request.post(`/rates/${activeTab.value}/import`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    }) as any
    if (res.success) {
      ElMessage.success(res.message || '导入成功')
      fetchData()
    } else {
      ElMessage.error(res.message || '导入失败')
    }
  } catch (err) {
    ElMessage.error('导入出错，请检查模板格式')
  }
  return false // 阻止默认上传动作
}
</script>
