import { ref } from 'vue'

const notifications = ref([])
let ws = null

export function useWebSocket() {
  function connect() {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    ws = new WebSocket(`${protocol}//${location.host}/ws`)

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data)
      notifications.value.unshift({ ...msg, time: new Date() })
      if (notifications.value.length > 50) notifications.value.pop()

      if (msg.type === 'reminder' && Notification.permission === 'granted') {
        new Notification('Claude Work Tracker', { body: msg.data.message })
      }
      if (msg.type === 'git_commit' && Notification.permission === 'granted') {
        new Notification(`[${msg.data.task_name}] New commit`, {
          body: msg.data.commit.message,
        })
      }
      // Claude Code session notifications
      if (msg.type === 'claude_session_done' && Notification.permission === 'granted') {
        new Notification('Claude Code Finished', {
          body: msg.data.message,
        })
      }
      if (msg.type === 'claude_task_completed' && Notification.permission === 'granted') {
        new Notification('Step Completed', {
          body: `[${msg.data.project_dir}] ${msg.data.task_subject} (${msg.data.completed}/${msg.data.total})`,
        })
      }
      if (msg.type === 'claude_all_tasks_done' && Notification.permission === 'granted') {
        new Notification('All Steps Done!', {
          body: msg.data.message,
        })
      }
    }

    ws.onclose = () => setTimeout(connect, 3000)
  }

  function requestNotification() {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission()
    }
  }

  return { notifications, connect, requestNotification }
}
