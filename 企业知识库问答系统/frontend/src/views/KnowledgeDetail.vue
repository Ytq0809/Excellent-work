<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { knowledgeApi } from '../api'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const kbId = Number(route.params.id)

const kb = ref<any>(null)
const documents = ref<any[]>([])
const loading = ref(false)
const uploading = ref(false)
const editDialogVisible = ref(false)
const editForm = ref({ name: '', description: '', chunk_size: 500, chunk_overlap: 100 })

onMounted(async () => {
  await loadKB()
  await loadDocs()
})

async function loadKB() {
  try {
    const res = await knowledgeApi.getBase(kbId)
    kb.value = res.data
    editForm.value = { ...res.data }
  } catch {
    ElMessage.error('知识库不存在')
    router.push('/knowledge')
  }
}

async function loadDocs() {
  loading.value = true
  try {
    const res = await knowledgeApi.getDocuments(kbId)
    documents.value = res.data
  } catch {}
  loading.value = false
}

async function handleUpload(files: File[]) {
  if (!files || !files.length) return
  uploading.value = true
  try {
    await knowledgeApi.uploadDocuments(kbId, files)
    ElMessage.success('上传成功，文档正在处理中...')
    await loadDocs()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '上传失败')
  }
  uploading.value = false
}

async function deleteDoc(docId: number) {
  try {
    await knowledgeApi.deleteDocument(kbId, docId)
    documents.value = documents.value.filter(d => d.id !== docId)
    ElMessage.success('删除成功')
  } catch {}
}

async function updateKB() {
  try {
    await knowledgeApi.updateBase(kbId, editForm.value)
    editDialogVisible.value = false
    ElMessage.success('更新成功')
    await loadKB()
  } catch {}
}

function statusTag(status: string) {
  const map: Record<string, string> = {
    ready: 'success',
    processing: 'warning',
    failed: 'danger',
  }
  return map[status] || 'info'
}

function statusText(status: string) {
  const map: Record<string, string> = {
    ready: '已完成',
    processing: '处理中',
    failed: '失败',
  }
  return map[status] || status
}

function formatSize(bytes: number) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
}
</script>

<template>
  <div class="kb-detail">
    <!-- 知识库信息 -->
    <div class="kb-header">
      <div>
        <el-button text @click="router.push('/knowledge')">
          <el-icon><ArrowLeft /></el-icon> 返回
        </el-button>
        <h2 v-if="kb">{{ kb.name }}</h2>
      </div>
      <div class="kb-actions">
        <el-button @click="editDialogVisible = true">
          <el-icon><Edit /></el-icon> 编辑
        </el-button>
        <el-upload
          :show-file-list="false"
          :multiple="true"
          :auto-upload="false"
          :on-change="(f: any) => { if(f.raw) handleUpload([f.raw]) }"
          accept=".pdf,.docx,.doc,.txt,.md,.html"
        >
          <el-button type="primary" :loading="uploading">
            <el-icon><Upload /></el-icon> 上传文档
          </el-button>
        </el-upload>
      </div>
    </div>

    <!-- 文档列表 -->
    <el-table :data="documents" v-loading="loading" stripe>
      <el-table-column prop="filename" label="文件名" min-width="250" />
      <el-table-column prop="file_type" label="格式" width="80" align="center" />
      <el-table-column prop="file_size" label="大小" width="100" align="center">
        <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
      </el-table-column>
      <el-table-column prop="chunk_count" label="分块数" width="80" align="center" />
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)" size="small">
            {{ statusText(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="上传时间" width="170">
        <template #default="{ row }">
          {{ new Date(row.created_at).toLocaleString() }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" align="center">
        <template #default="{ row }">
          <el-popconfirm title="确定删除?" @confirm="deleteDoc(row.id)">
            <template #reference>
              <el-button size="small" type="danger" text>删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!loading && documents.length === 0" description="还没有文档，点击右上角上传" />

    <!-- 编辑对话框 -->
    <el-dialog v-model="editDialogVisible" title="编辑知识库" width="500px">
      <el-form :model="editForm" label-width="90px">
        <el-form-item label="名称">
          <el-input v-model="editForm.name" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editForm.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="分块大小">
          <el-input-number v-model="editForm.chunk_size" :min="100" :max="2000" :step="100" />
        </el-form-item>
        <el-form-item label="分块重叠">
          <el-input-number v-model="editForm.chunk_overlap" :min="0" :max="500" :step="50" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="updateKB">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.kb-detail {
  padding: 24px;
  max-width: 1200px;
  margin: 0 auto;
}

.kb-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  gap: 16px;
}

.kb-header h2 {
  margin: 8px 0 0;
}

.kb-actions {
  display: flex;
  gap: 8px;
}
</style>
