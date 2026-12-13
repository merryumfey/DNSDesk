<script setup>

// =================================================================================================================================
//                                                     CHANGE PASSWORD
// =================================================================================================================================

// Change password page: sends the old and new password to the backend
import { ref } from 'vue'
import { api } from '../api'

const oldPassword = ref('')
const newPassword = ref('')
const error = ref('')
const message = ref('')

async function submit() {
  error.value = ''
  message.value = ''

  const res = await api('/auth/change-password', 'POST', {
    old_password: oldPassword.value,
    new_password: newPassword.value,
  })

  if (res.success) {
    message.value = 'Password changed'
    oldPassword.value = ''
    newPassword.value = ''
  } else {
    error.value = res.error || 'Could not change password'
  }
}
</script>

<template>
  <h2>Change password</h2>
  <form @submit.prevent="submit">
    <div><input v-model="oldPassword" type="password" placeholder="Old password" required /></div>
    <div><input v-model="newPassword" type="password" placeholder="New password (min 6 characters)" required /></div>
    <button type="submit">Change password</button>
    <p v-if="message" style="color: green">{{ message }}</p>
    <p v-if="error" style="color: red">{{ error }}</p>
  </form>
</template>
