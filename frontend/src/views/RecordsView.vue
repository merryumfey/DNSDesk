<script setup>

// =================================================================================================================================
//                                                     RECORDS
// =================================================================================================================================

// Records page: form to add a DNS record + table of stored records
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { auth, loadUser } from '../auth'

const router = useRouter()
const records = ref([])
const error = ref('')
const message = ref('')

const form = ref({ name: '', type: 'A', value: '', ttl: 3600, priority: '' })

async function loadRecords() {
  const res = await api('/dns/records')
  if (res.status === 401) {
    // Not logged in: go to the login page
    router.push('/login')
    return
  }
  if (res.success) {
    // Accept either a plain list or a list inside an object
    records.value = Array.isArray(res.data) ? res.data : (res.data?.records ?? [])
  } else {
    error.value = res.error || 'Could not load records'
  }
}

async function submit() {
  error.value = ''
  message.value = ''

  const body = {
    name: form.value.name,
    type: form.value.type,
    value: form.value.value,
    ttl: Number(form.value.ttl),
  }
  // Only MX records take a priority (the backend rejects it otherwise)
  if (form.value.type === 'MX') {
    body.priority = Number(form.value.priority)
  }

  const res = await api('/dns/records', 'POST', body)
  if (res.success) {
    message.value = 'Record added'
    form.value = { name: '', type: 'A', value: '', ttl: 3600, priority: '' }
    await loadRecords()
  } else {
    error.value = res.error || 'Could not add record'
  }
}

onMounted(async () => {
  // Make sure we know who is logged in before showing the page
  if (!auth.loaded) await loadUser()
  if (!auth.user) {
    router.push('/login')
    return
  }
  await loadRecords()
})
</script>

<template>
  <h2>Add DNS record</h2>
  <form @submit.prevent="submit">
    <div><input v-model="form.name" placeholder="Name (e.g. www.example.com)" required /></div>
    <div>
      <select v-model="form.type">
        <option>A</option>
        <option>AAAA</option>
        <option>CNAME</option>
        <option>MX</option>
      </select>
    </div>
    <div><input v-model="form.value" placeholder="Value (IP or hostname)" required /></div>
    <div><input v-model="form.ttl" type="number" min="60" max="86400" placeholder="TTL" required /></div>
    <div v-if="form.type === 'MX'">
      <input v-model="form.priority" type="number" min="0" max="65535" placeholder="Priority (MX only)" required />
    </div>
    <button type="submit">Add record</button>
    <p v-if="message" style="color: green">{{ message }}</p>
    <p v-if="error" style="color: red">{{ error }}</p>
  </form>

  <h2>Stored records</h2>
  <p v-if="records.length === 0">No records yet.</p>
  <table v-else border="1" cellpadding="6">
    <thead>
      <tr><th>ID</th><th>Name</th><th>Type</th><th>Value</th><th>TTL</th><th>Priority</th></tr>
    </thead>
    <tbody>
      <tr v-for="r in records" :key="r.id">
        <td>{{ r.id }}</td>
        <td>{{ r.name }}</td>
        <td>{{ r.type }}</td>
        <td>{{ r.value }}</td>
        <td>{{ r.ttl }}</td>
        <td>{{ r.priority ?? '-' }}</td>
      </tr>
    </tbody>
  </table>
</template>
