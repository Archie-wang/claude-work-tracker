<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useWebSocket } from './stores/websocket.js'
import { useTaskStore } from './stores/taskStore.js'
import { useTheme } from './stores/theme.js'
import Navbar from './components/Navbar.vue'
import TaskForm from './components/TaskForm.vue'

const { connect, requestNotification } = useWebSocket()
const store = useTaskStore()
const { initTheme } = useTheme()

const showForm = ref(false)
const formPriority = ref('high')

function openForm(priority = 'high') {
  formPriority.value = priority
  showForm.value = true
}

function onCreated() {
  showForm.value = false
  store.fetchTasks()
}

function onKeydown(e) {
  if (showForm.value) return
  // Command+1 = high priority, Command+2 = low priority
  if (e.metaKey && e.key === '1') {
    e.preventDefault()
    openForm('high')
  } else if (e.metaKey && e.key === '2') {
    e.preventDefault()
    openForm('low')
  }
}

onMounted(() => {
  initTheme()
  connect()
  requestNotification()
  window.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <Navbar @new-task="openForm" />
  <main style="flex:1;">
    <router-view />
  </main>
  <TaskForm
    v-if="showForm"
    :defaultPriority="formPriority"
    @close="showForm = false"
    @created="onCreated"
  />
</template>
