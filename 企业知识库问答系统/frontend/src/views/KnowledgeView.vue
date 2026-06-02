<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { knowledgeApi } from '../api'
import { ElMessage } from 'element-plus'

const router = useRouter()
const bases = ref<any[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const formData = ref({ name: '', description: '', chunk_size: 500, chunk_overlap: 100 })

onMounted(async () => {
  await loadBases()
})

async function loadBases() {
  loading.value = true
  try {
    const res = await knowledgeApi.getBases()
    bases.value = res.data
  } catch {}
  loading.value = false
}

async function createBase() {
  if (!formData.value.name.trim()) return
  try {
    await knowledgeApi.createBase(formData.value)
    dialogVisible.value = false
    formData.value = { name: '', description: '', chunk_size: 500, chunk_overlap: 100 }
    await loadBases()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  }
}

async function deleteBase(id: number) {
  try {
    await knowledgeApi.deleteBase(id)
    await loadBases()
  } catch {}
}

function goToDetail(id: number) {
  router.push(`/knowledge/${id}`)
}
</script>

<template>
  <div class="knowledge-page">
    <div class="page-header">
      <h2>知识库管理</h2>
      <el-button type="primary" @click="dialogVisible = true">
        <el-icon><Plus /></el-icon> 新建知识库
      </el-button>
    </div>

    <el-table :data="bases" v-loading="loading" stripe style="width: 100%">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="name" label="名称" min-width="160" />
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="doc_count" label="文档数" width="80" align="center" />
      <el-table-column prop="chunk_size" label="分块大小" width="100" align="center" />
      <el-table-column prop="created_at" label="创建时间" width="170">
        <template #default="{ row }">
          {{ new Date(row.created_at).toLocaleString() }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160" align="center">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="goToDetail(row.id)">管理</el-button>
          <el-popconfirm title="确定删除?" @confirm="deleteBase(row.id)">
            <template #reference>
              <el-button size="small" type="danger">删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!loading && bases.length === 0" description="还没有知识库，点击右上角创建" />

    <!-- 新建对话框 -->
    <el-dialog v-model="dialogVisible" title="新建知识库" width="500px">
      <el-form :model="formData" label-width="90px">
        <el-form-item label="名称" required>
          <el-input v-model="formData.name" placeholder="知识库名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="formData.description" type="textarea" :rows="2" placeholder="可选描述" />
        </el-form-item>
        <el-form-item label="分块大小">
          <el-input-number v-model="formData.chunk_size" :min="100" :max="2000" :step="100" />
        </el-form-item>
        <el-form-item label="分块重叠">
          <el-input-number v-model="formData.chunk_overlap" :min="0" :max="500" :step="50" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createBase">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.knowledge-page {
  padding: 24px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0;
}
</style>
