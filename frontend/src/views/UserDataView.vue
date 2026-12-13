<script setup>

// =================================================================================================================================
//                                                      USER DATA (ADMIN)
// =================================================================================================================================

// admin only: every user's saved name + phone number, with the owner's email and Edit / Delete on each row
// Edit turns that one row's cells into text boxes, and Save sends the change to the backend (PATCH)
// a normal user who opens this page is sent back to the records page
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { auth, loadUser } from '../auth'

const router = useRouter()
const entries = ref([])
const error = ref('')
const message = ref('')

// owner id -> owner email, filled from the users list
const emailById = ref({})

// id of the row being edited, or null when no row is in edit mode
const editingId = ref(null)
const editForm = ref({ name: '', phone: '' })

async function loadEntries() {
  // the entries only carry the owner's id, so also load the users list to turn that id into an email
  const [res, usersRes] = await Promise.all([api('/records'), api('/admin/users')])

  if (res.status === 401) {
    router.push('/login')
    return
  }
  if (res.success) {
    entries.value = res.data
  } else {
    error.value = res.error || 'Could not load user data'
  }

  // build { 3: 'web2@example.com', ... } so each row can look its owner up by id
  if (usersRes.success) {
    const list = Array.isArray(usersRes.data) ? usersRes.data : (usersRes.data?.users ?? [])
    emailById.value = Object.fromEntries(list.map(u => [u.id, u.email]))
  }
}

// switch one row into edit mode and copy its values into the text boxes
function startEdit(e) {
  error.value = ''
  message.value = ''
  editingId.value = e.id
  editForm.value = { name: e.name, phone: e.phone }
}

// leave edit mode without saving
function cancelEdit() {
  editingId.value = null
}

async function saveEdit(id) {
  error.value = ''
  message.value = ''

  const res = await api(`/records/${id}`, 'PATCH', {
    name: editForm.value.name,
    phone: editForm.value.phone,
  })

  if (res.success) {
    message.value = 'Entry updated'
    editingId.value = null
    await loadEntries()
  } else {
    error.value = res.error || 'Could not update entry'
  }
}

async function removeEntry(id) {
  error.value = ''
  message.value = ''

  // ask first, so a stray click doesn't delete anything
  if (!confirm('Delete this entry?')) return

  const res = await api(`/records/${id}`, 'DELETE')
  if (res.success) {
    message.value = 'Entry deleted'
    // if we were editing the entry we just deleted, leave edit mode
    if (editingId.value === id) editingId.value = null
    await loadEntries()
  } else {
    error.value = res.error || 'Could not delete entry'
  }
}

onMounted(async () => {
  // Make sure we know who is logged in before showing the page
  if (!auth.loaded) await loadUser()
  if (!auth.user) {
    router.push('/login')
    return
  }
  // only admins may be here
  if (auth.user.role !== 'admin') {
    router.push('/records')
    return
  }
  await loadEntries()
})
</script>

<template>
  <h2>User data</h2>

  <p v-if="message" style="color: #9caf88">{{ message }}</p>
  <p v-if="error" style="color: #d98b8b">{{ error }}</p>

  <p v-if="entries.length === 0">No user has saved any data yet.</p>

  <!-- table-wrap lets a wide table scroll inside the card instead of overflowing it -->
  <div v-else class="table-wrap">
    <table>
      <thead>
        <tr><th>Owner</th><th>Name</th><th>Phone</th><th></th></tr>
      </thead>
      <tbody>
        <!-- the id is still used as the row key, it is just not shown -->
        <tr v-for="e in entries" :key="e.id">
          <!-- the owner's email; a dash if it cannot be found (an id is never shown) -->
          <td>{{ emailById[e.owner_id] ?? '-' }}</td>

          <!-- this row is being edited: text boxes + Save / Cancel / Delete -->
          <template v-if="editingId === e.id">
            <td><input v-model="editForm.name" /></td>
            <td><input v-model="editForm.phone" /></td>
            <td>
              <div class="actions">
                <button @click="saveEdit(e.id)">Save</button>
                <button type="button" @click="cancelEdit">Cancel</button>

                <!-- Delete (red button with a bin icon) -->
                <button class="icon-btn danger" title="Delete" @click="removeEntry(e.id)">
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

          <!-- normal row: plain text + Edit / Delete icons -->
          <template v-else>
            <td>{{ e.name }}</td>
            <td>{{ e.phone }}</td>
            <td>
              <div class="actions">
                <!-- Edit (pencil icon) -->
                <button class="icon-btn" title="Edit" @click="startEdit(e)">
                  <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M12 20h9" />
                    <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z" />
                  </svg>
                </button>

                <!-- Delete (red button with a bin icon) -->
                <button class="icon-btn danger" title="Delete" @click="removeEntry(e.id)">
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
