<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useTheme } from '../stores/theme.js'

const router = useRouter()
const emit = defineEmits(['new-task'])
const { themes, current, setTheme } = useTheme()
const showPicker = ref(false)

const authorName = ref(localStorage.getItem('cc-tracker-author') || 'Archie Wang')
const showAuthorEdit = ref(false)
const authorInput = ref('')

function openAuthorEdit(e) {
  e.stopPropagation()
  authorInput.value = authorName.value
  showAuthorEdit.value = true
}

function saveAuthor() {
  const name = authorInput.value.trim()
  if (name) {
    authorName.value = name
    localStorage.setItem('cc-tracker-author', name)
  }
  showAuthorEdit.value = false
}
</script>

<template>
  <nav class="navbar">
    <div class="nav-left" @click="router.push('/')" style="cursor:pointer">
      <span class="nav-logo">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>
      </span>
      <span class="nav-title">
        <span class="t-letter" style="--i:0">C</span><span class="t-letter" style="--i:1">C</span><span class="t-space" style="--i:2">&nbsp;</span><span class="t-letter" style="--i:3">T</span><span class="t-letter" style="--i:4">r</span><span class="t-letter" style="--i:5">a</span><span class="t-letter" style="--i:6">c</span><span class="t-letter" style="--i:7">k</span><span class="t-letter" style="--i:8">e</span><span class="t-letter" style="--i:9">r</span>
      </span>
      <span class="nav-author" @click="openAuthorEdit" title="Click to edit">{{ authorName }}</span>
    </div>
    <!-- Author edit modal -->
    <div v-if="showAuthorEdit" class="author-overlay" @click.self="showAuthorEdit = false">
      <div class="author-modal">
        <div class="author-modal-header">
          <span>Edit Signature</span>
          <button class="author-close" @click="showAuthorEdit = false">&times;</button>
        </div>
        <input
          class="author-input"
          v-model="authorInput"
          placeholder="Your name..."
          autofocus
          @keyup.enter="saveAuthor"
        />
        <div class="author-modal-footer">
          <button @click="showAuthorEdit = false">Cancel</button>
          <button class="primary" @click="saveAuthor">Save</button>
        </div>
      </div>
    </div>
    <div class="nav-right">
      <div class="theme-picker-wrap">
        <button class="theme-toggle" @click="showPicker = !showPicker" title="Switch theme">
          <span class="theme-icon">{{ themes.find(t => t.id === current)?.icon }}</span>
        </button>
        <div v-if="showPicker" class="theme-dropdown" @mouseleave="showPicker = false">
          <button
            v-for="t in themes"
            :key="t.id"
            class="theme-option"
            :class="{ active: current === t.id }"
            @click="setTheme(t.id); showPicker = false"
          >
            <span class="theme-opt-icon">{{ t.icon }}</span>
            <span>{{ t.label }}</span>
            <span v-if="current === t.id" class="check-mark">✓</span>
          </button>
        </div>
      </div>
      <button class="new-btn high" @click="emit('new-task', 'high')">
        + High
        <kbd>&#8984;1</kbd>
      </button>
      <button class="new-btn low" @click="emit('new-task', 'low')">
        + Low
        <kbd>&#8984;2</kbd>
      </button>
    </div>
  </nav>
</template>

<style scoped>
.navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 28px;
  background: var(--bg-secondary);
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  z-index: 100;
}
.nav-left { display: flex; align-items: center; gap: 10px; }
.nav-logo {
  background: var(--logo-bg);
  color: var(--logo-color);
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
}
.nav-title {
  font-family: 'Playfair Display', Georgia, serif;
  font-style: italic;
  font-weight: 600;
  font-size: 20px;
  color: var(--text-primary);
  display: inline-flex;
}
.t-letter, .t-space {
  display: inline-block;
  animation: letter-fade 6s ease-in-out infinite;
  animation-delay: calc(var(--i) * 0.15s);
}
@keyframes letter-fade {
  0%, 8%   { opacity: 1; filter: blur(0); }
  10%      { opacity: 0; filter: blur(2px); }
  14%      { opacity: 1; filter: blur(0); }
  16%      { opacity: 0; filter: blur(1.5px); }
  20%, 100% { opacity: 1; filter: blur(0); }
}

.nav-author {
  font-family: 'Dancing Script', cursive;
  font-weight: 700;
  font-size: 15px;
  color: var(--accent);
  letter-spacing: 0.5px;
  padding-left: 10px;
  border-left: 1px solid var(--border);
  line-height: 1;
  opacity: 0.85;
  cursor: pointer;
  transition: opacity 0.15s;
}
.nav-author:hover { opacity: 1; }

/* Author edit modal */
.author-overlay {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.25);
  display: flex; align-items: center; justify-content: center;
  z-index: 500;
}
.author-modal {
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: 14px;
  width: 340px;
  max-width: 90vw;
  box-shadow: var(--shadow-md);
  padding: 20px;
}
.author-modal-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 16px;
  font-size: 15px; font-weight: 600; color: var(--text-primary);
}
.author-close {
  background: none; border: none; font-size: 20px; color: var(--text-muted);
  cursor: pointer; padding: 0; line-height: 1;
}
.author-close:hover { color: var(--text-primary); }
.author-input {
  width: 100%;
  padding: 10px 14px;
  font-family: 'Dancing Script', cursive;
  font-size: 18px;
  font-weight: 700;
  color: var(--accent);
  background: var(--bg-primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  outline: none;
  margin-bottom: 16px;
}
.author-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px rgba(79,70,229,0.1); }
.author-modal-footer { display: flex; justify-content: flex-end; gap: 8px; }

/* TV glitch for logo — removed, now static */

.nav-right { display: flex; align-items: center; gap: 10px; }

.new-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  font-size: 13px;
  font-weight: 600;
  border-radius: var(--radius-sm);
  cursor: pointer;
  border: none;
  transition: all 0.15s;
}
.new-btn.high {
  background: var(--high-btn-bg);
  color: var(--high-btn-color);
  border: 1px solid var(--high-btn-border);
}
.new-btn.high:hover { background: var(--accent-hover); color: #fff; }
.new-btn.low {
  background: var(--bg-primary);
  color: var(--text-primary);
  border: 1px solid var(--border);
}
.new-btn.low:hover { border-color: var(--accent); color: var(--accent); }

.new-btn kbd {
  font-family: inherit;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 4px;
  background: rgba(255,255,255,0.2);
  opacity: 0.7;
}
.new-btn.low kbd {
  background: var(--border);
}

/* Theme picker */
.theme-picker-wrap {
  position: relative;
}
.theme-toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  padding: 0;
  border-radius: 50%;
  border: 1px solid var(--border);
  background: var(--bg-primary);
  cursor: pointer;
  font-size: 18px;
  transition: all 0.15s;
}
.theme-toggle:hover {
  border-color: var(--accent);
  transform: scale(1.08);
}
.theme-icon { line-height: 1; }

.theme-dropdown {
  position: absolute;
  top: 42px;
  right: 0;
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-md);
  padding: 6px;
  z-index: 300;
  min-width: 160px;
}
.theme-option {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 8px 12px;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--text-primary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.12s;
}
.theme-option:hover {
  background: var(--bg-hover);
}
.theme-option.active {
  background: var(--accent-light);
  color: var(--accent);
}
.theme-opt-icon { font-size: 16px; }
.check-mark {
  margin-left: auto;
  color: var(--accent);
  font-weight: 700;
}
</style>
