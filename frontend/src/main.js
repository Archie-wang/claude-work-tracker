import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import './style.css'

import TaskList from './components/TaskList.vue'
import TaskDetail from './components/TaskDetail.vue'

const routes = [
  { path: '/', component: TaskList },
  { path: '/task/:id', component: TaskDetail, props: true },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
