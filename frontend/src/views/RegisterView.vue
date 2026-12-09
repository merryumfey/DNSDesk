<script setup>

// =================================================================================================================================
//                                                     REGISTER
// =================================================================================================================================

// Register page: creates a new account, then sends the user to the login page
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'

const router = useRouter()
const email = ref('')
const password = ref('')
const error = ref('')

async function submit() {
  error.value = ''
  const res = await api('/auth/signup', 'POST', {
    email: email.value,
    password: password.value,
  })

  if (res.success) {
    router.push('/login')
  } else {
    error.value = res.error || 'Signup failed'
  }
}
</script>

<template>
  <h2>Register</h2>
  <form @submit.prevent="submit">
    <div><input v-model="email" type="email" placeholder="Email" required /></div>
    <div><input v-model="password" type="password" placeholder="Password (min 6 characters)" required /></div>
    <button type="submit">Register</button>
    <p v-if="error" style="color: red">{{ error }}</p>
  </form>
</template>
