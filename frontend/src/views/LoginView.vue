<script setup>

// =================================================================================================================================
//                                                     LOGIN
// =================================================================================================================================


// Login page: sends email + password, the backend sets the HttpOnly cookie
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { loadUser } from '../auth'

const router = useRouter()
const email = ref('')
const password = ref('')
const error = ref('')

async function submit() {
  error.value = ''
  const res = await api('/auth/login', 'POST', {
    email: email.value,
    password: password.value,
  })

  if (res.success) {
    // Ask /auth/me who we are now, then go to the records page
    await loadUser()
    router.push('/records')
  } else {
    error.value = res.error || 'Login failed'
  }
}
</script>

<template>
  <h2>Login</h2>
  <form @submit.prevent="submit">
    <div><input v-model="email" type="email" placeholder="Email" required /></div>
    <div><input v-model="password" type="password" placeholder="Password" required /></div>
    <button type="submit">Login</button>
    <p v-if="error" style="color: red">{{ error }}</p>
  </form>
</template>
