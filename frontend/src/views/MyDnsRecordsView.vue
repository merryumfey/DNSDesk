<script setup>

// =================================================================================================================================
//                                                     MY DNS RECORDS
// =================================================================================================================================

// the records YOU own: add new ones, edit them, delete them
// the same form does both jobs: if `editingId` is set it saves a change (PATCH), otherwise it adds a new record (POST)
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { auth, loadUser } from '../auth'

const router = useRouter()
const records = ref([])
const error = ref('')
const message = ref('')

// null means "adding a new record"; a number means "editing the record with that id"
const editingId = ref(null)

const emptyForm = { name: '', type: 'A', value: '', ttl: 3600, priority: '' }
const form = ref({ ...emptyForm })

async function loadRecords() {
  const res = await api('/dns/records/mine')
  if (res.status === 401) {
    router.push('/login')
    return
  }
  if (res.success) {
    records.value = res.data
  } else {
    error.value = res.error || 'Could not load records'
  }
}

// copy a table row into the form and switch the form to "edit" mode
function startEdit(r) {
  error.value = ''
  message.value = ''
  editingId.value = r.id
  form.value = { name: r.name, type: r.type, value: r.value, ttl: r.ttl, priority: r.priority ?? '' }
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

// leave edit mode and empty the form
function cancelEdit() {
  editingId.value = null
  form.value = { ...emptyForm }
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

  // editing -> PATCH the existing record, adding -> POST a new one
  const res = editingId.value
    ? await api(`/dns/records/${editingId.value}`, 'PATCH', body)
    : await api('/dns/records', 'POST', body)

  if (res.success) {
    message.value = editingId.value ? 'Record updated' : 'Record added'
    cancelEdit()
    await loadRecords()
  } else {
    error.value = res.error || 'Could not save record'
  }
}

async function removeRecord(id) {
  error.value = ''
  message.value = ''

  // ask first, so a stray click doesn't delete anything
  if (!confirm('Delete this record?')) return

  const res = await api(`/dns/records/${id}`, 'DELETE')
  if (res.success) {
    message.value = 'Record deleted'
    // if we were editing the record we just deleted, leave edit mode
    if (editingId.value === id) cancelEdit()
    await loadRecords()
  } else {
    error.value = res.error || 'Could not delete record'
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
  <h2>{{ editingId ? 'Edit DNS record' : 'Add DNS record' }}</h2>
  <form @submit.prevent="submit">
    <input v-model="form.name" placeholder="Name (e.g. www.example.com)" required />
    <select v-model="form.type">
      <option>A</option>
      <option>AAAA</option>
      <option>CNAME</option>
      <option>MX</option>
    </select>
    <input v-model="form.value" placeholder="Value (IP or hostname)" required />
    <input v-model="form.ttl" type="number" min="60" max="86400" placeholder="TTL" required />
    <input v-if="form.type === 'MX'" v-model="form.priority" type="number" min="0" max="65535" placeholder="Priority (MX only)" required />
    <div>
      <button type="submit">{{ editingId ? 'Save changes' : 'Add record' }}</button>
      <button v-if="editingId" type="button" @click="cancelEdit">Cancel</button>
    </div>
  </form>

  <p v-if="message" style="color: #9caf88">{{ message }}</p>
  <p v-if="error" style="color: #d98b8b">{{ error }}</p>

  <h2>My DNS records</h2>
  <p v-if="records.length === 0">You have no records yet.</p>

  <!-- table-wrap lets a wide table scroll inside the card instead of overflowing it -->
  <div v-else class="table-wrap">
    <table>
      <thead>
        <tr><th>Name</th><th>Type</th><th>Value</th><th>TTL</th><th>Priority</th><th></th></tr>
      </thead>
      <tbody>
        <!-- the id is still used as the row key, it is just not shown -->
        <tr v-for="r in records" :key="r.id">
          <td>{{ r.name }}</td>
          <td>{{ r.type }}</td>
          <td>{{ r.value }}</td>
          <td>{{ r.ttl }}</td>
          <td>{{ r.priority ?? '-' }}</td>
          <td>
            <div class="actions">
              <!-- Edit (pencil icon) -->
              <button class="icon-btn" title="Edit" @click="startEdit(r)">
                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M12 20h9" />
                  <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z" />
                </svg>
              </button>

              <!-- Delete (red button with a bin icon) -->
              <button class="icon-btn danger" title="Delete" @click="removeRecord(r.id)">
                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <polyline points="3 6 5 6 21 6" />
                  <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
                  <path d="M10 11v6" />
                  <path d="M14 11v6" />
                  <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
                </svg>
              </button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
