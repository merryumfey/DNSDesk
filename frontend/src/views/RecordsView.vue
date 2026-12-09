<script setup>

// =================================================================================================================================
//                                                     RECORDS
// =================================================================================================================================

// Records page: ALL DNS records from ALL users, read-only for normal users
// only an admin sees Edit and Delete buttons on every row
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { auth, loadUser } from '../auth'

const router = useRouter()
const records = ref([])
const error = ref('')
const message = ref('')

// true only when the logged-in user is an admin (decides if the Edit / Delete column shows)
const isAdmin = computed(() => auth.user?.role === 'admin')

// id of the row being edited, or null when no row is in edit mode
const editingId = ref(null)
const editForm = ref({ name: '', type: 'A', value: '', ttl: 3600, priority: '' })

async function loadRecords() {
  const res = await api('/dns/records')
  if (res.status === 401) {
    // Not logged in: go to the login page
    router.push('/login')
    return
  }
  if (res.success) {
    records.value = res.data
  } else {
    error.value = res.error || 'Could not load records'
  }
}

// admin only: switch one row into edit mode and copy its values into the input boxes
function startEdit(r) {
  error.value = ''
  message.value = ''
  editingId.value = r.id
  editForm.value = { name: r.name, type: r.type, value: r.value, ttl: r.ttl, priority: r.priority ?? '' }
}

// leave edit mode without saving
function cancelEdit() {
  editingId.value = null
}

// admin only: send the changes of the row being edited (PATCH), then reload the table
async function saveEdit(id) {
  error.value = ''
  message.value = ''

  const body = {
    name: editForm.value.name,
    type: editForm.value.type,
    value: editForm.value.value,
    ttl: Number(editForm.value.ttl),
  }
  // Only MX records take a priority (the backend rejects it otherwise)
  if (editForm.value.type === 'MX') {
    body.priority = Number(editForm.value.priority)
  }

  const res = await api(`/dns/records/${id}`, 'PATCH', body)
  if (res.success) {
    message.value = 'Record updated'
    editingId.value = null
    await loadRecords()
  } else {
    error.value = res.error || 'Could not update record'
  }
}

// admin only: delete any record, then reload the table
async function removeRecord(id) {
  error.value = ''
  message.value = ''

  // ask first, so a stray click doesn't delete anything
  if (!confirm('Delete this record?')) return

  const res = await api(`/dns/records/${id}`, 'DELETE')
  if (res.success) {
    message.value = 'Record deleted'
    // if we were editing the record we just deleted, leave edit mode
    if (editingId.value === id) editingId.value = null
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
  <h2>All DNS records</h2>

  <p v-if="message" style="color: #9caf88">{{ message }}</p>
  <p v-if="error" style="color: #d98b8b">{{ error }}</p>

  <p v-if="records.length === 0">No records yet.</p>

  <!-- table-wrap lets a wide table scroll inside the card instead of overflowing it -->
  <div v-else class="table-wrap">
    <table>
      <thead>
        <tr>
          <th>Name</th><th>Type</th><th>Value</th><th>TTL</th><th>Priority</th><th>Owner</th>
          <th v-if="isAdmin"></th>
        </tr>
      </thead>
      <tbody>
        <!-- the id is still used as the row key, it is just not shown -->
        <tr v-for="r in records" :key="r.id">

          <!-- this row is being edited (admin only): input boxes -->
          <template v-if="isAdmin && editingId === r.id">
            <td><input v-model="editForm.name" /></td>
            <td>
              <select v-model="editForm.type">
                <option>A</option>
                <option>AAAA</option>
                <option>CNAME</option>
                <option>MX</option>
              </select>
            </td>
            <td><input v-model="editForm.value" /></td>
            <td><input v-model="editForm.ttl" type="number" min="60" max="86400" /></td>
            <!-- only MX records have a priority -->
            <td>
              <input v-if="editForm.type === 'MX'" v-model="editForm.priority" type="number" min="0" max="65535" />
              <span v-else>-</span>
            </td>
            <td>{{ r.owner_email }}</td>
            <td>
              <div class="actions">
                <button @click="saveEdit(r.id)">Save</button>
                <button type="button" @click="cancelEdit">Cancel</button>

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
          </template>

          <!-- normal row: plain text (+ Edit / Delete icons for admins) -->
          <template v-else>
            <td>{{ r.name }}</td>
            <td>{{ r.type }}</td>
            <td>{{ r.value }}</td>
            <td>{{ r.ttl }}</td>
            <td>{{ r.priority ?? '-' }}</td>
            <td>{{ r.owner_email }}</td>
            <td v-if="isAdmin">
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
          </template>
        </tr>
      </tbody>
    </table>
  </div>
</template>
