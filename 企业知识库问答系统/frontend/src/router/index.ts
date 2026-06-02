import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      redirect: '/chat',
    },
    {
      path: '/chat',
      name: 'Chat',
      component: () => import('../views/ChatView.vue'),
    },
    {
      path: '/chat/:sessionId',
      name: 'ChatSession',
      component: () => import('../views/ChatView.vue'),
    },
    {
      path: '/knowledge',
      name: 'Knowledge',
      component: () => import('../views/KnowledgeView.vue'),
    },
    {
      path: '/knowledge/:id',
      name: 'KnowledgeDetail',
      component: () => import('../views/KnowledgeDetail.vue'),
    },
  ],
})

export default router
