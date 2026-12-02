<template>
  <div class="auth-wrap">
    <div class="auth-card">
      <div class="auth-brand">
        <span class="logo">🎯</span>
        <div>
          <h1>Campus OS</h1>
          <p class="sub">任务管理系统</p>
        </div>
      </div>

      <div class="auth-tabs">
        <button :class="{ on: mode === 'login' }" @click="switchMode('login')">登录</button>
        <button :class="{ on: mode === 'register' }" @click="switchMode('register')">注册</button>
      </div>

      <form @submit.prevent="submit">
        <div class="field">
          <label>用户名</label>
          <input v-model.trim="form.username" autocomplete="username" placeholder="3-32 个字符" />
        </div>
        <div class="field">
          <label>密码</label>
          <input v-model="form.password" type="password" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
                 placeholder="至少 6 位" />
        </div>
        <div v-if="mode === 'register'" class="field">
          <label>确认密码</label>
          <input v-model="form.confirm" type="password" autocomplete="new-password" placeholder="再输入一次密码" />
        </div>

        <p v-if="error" class="auth-error">{{ error }}</p>
        <p v-if="notice" class="auth-notice">{{ notice }}</p>

        <button class="btn primary auth-submit" type="submit" :disabled="busy">
          {{ busy ? '请稍候…' : (mode === 'login' ? '登录' : '注册并登录') }}
        </button>
      </form>

      <p class="auth-tip">
        {{ mode === 'login' ? '还没有账号？' : '已有账号？' }}
        <a @click="switchMode(mode === 'login' ? 'register' : 'login')">
          {{ mode === 'login' ? '注册一个' : '去登录' }}
        </a>
      </p>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { api } from '../api'

const emit = defineEmits(['success'])
const mode = ref('login')
const busy = ref(false)
const error = ref('')
const notice = ref('')
const form = reactive({ username: '', password: '', confirm: '' })

function switchMode(next) {
  mode.value = next
  error.value = ''
  notice.value = ''
  form.password = ''
  form.confirm = ''
}

async function submit() {
  if (busy.value) return
  error.value = ''
  notice.value = ''
  if (!form.username || !form.password) {
    error.value = '请填写用户名和密码'
    return
  }
  if (mode.value === 'register' && form.password !== form.confirm) {
    error.value = '两次输入的密码不一致'
    return
  }
  busy.value = true
  try {
    if (mode.value === 'register') {
      await api.register({ username: form.username, password: form.password })
    }
    const res = await api.login({ username: form.username, password: form.password })
    emit('success', res.user)
  } catch (e) {
    error.value = e.message || '操作失败'
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.auth-wrap {
  min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px;
}
.auth-card {
  width: 100%; max-width: 400px; background: var(--panel); border: 1px solid var(--line);
  border-radius: 18px; padding: 26px 24px; box-shadow: 0 18px 50px rgba(0, 0, 0, .35);
}
.auth-brand { display: flex; align-items: center; gap: 11px; margin-bottom: 20px; }
.logo { font-size: 26px; }
h1 { font-size: 18px; margin: 0; }
.sub { margin: 2px 0 0; font-size: 12px; color: var(--muted); }
.auth-tabs {
  display: flex; background: #0d1330; border: 1px solid var(--line);
  border-radius: 10px; padding: 3px; margin-bottom: 18px;
}
.auth-tabs button {
  flex: 1; background: transparent; color: var(--muted); padding: 8px 0;
  font-size: 14px; border-radius: 8px;
}
.auth-tabs button.on { background: var(--panel-2); color: var(--text); }
.auth-submit { width: 100%; margin-top: 6px; padding: 11px; }
.auth-error { color: #ff9b9b; font-size: 13px; margin: 0 0 10px; }
.auth-notice { color: var(--accent); font-size: 13px; margin: 0 0 10px; }
.auth-tip { font-size: 13px; color: var(--muted); text-align: center; margin: 16px 0 0; }
.auth-tip a { color: var(--accent); cursor: pointer; margin-left: 4px; }
</style>
