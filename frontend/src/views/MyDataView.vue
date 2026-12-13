<script setup>

// =================================================================================================================================
//                                                       MY DATA
// =================================================================================================================================

// your personal data: ONE name + phone number per user
// no entry yet -> the fields are open and Save creates it (POST)
// entry exists -> the fields are locked; Edit unlocks them and turns into Save (PATCH), Cancel goes back without saving
// Delete removes the entry
// the backend encrypts the phone number before storing it and decrypts it when sending it back
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { auth, loadUser } from '../auth'

const router = useRouter()
const error = ref('')
const message = ref('')

// your entry, or null if you haven't saved one yet
const mine = ref(null)
const form = ref({ name: '', phone: '' })

// true while the user has clicked Edit and hasn't saved or cancelled yet
const editing = ref(false)

// the fields can be typed in only when there is nothing saved yet, or when Edit was clicked
const canType = computed(() => !mine.value || editing.value)

// put the saved values (or empty values) into the form
function fillForm() {
  form.value = mine.value
    ? { name: mine.value.name, phone: mine.value.phone }
    : { name: '', phone: '' }
}

async function loadMine() {
  const res = await api('/records')
  if (res.status === 401) {
    router.push('/login')
    return
  }
  if (res.success) {
    // the list can hold other users' entries too (for an admin), so pick the one that belongs to us
    mine.value = res.data.find(e => e.owner_id === auth.user.id) ?? null
    editing.value = false
    fillForm()
  } else {
    error.value = res.error || 'Could not load your data'
  }
}

// unlock the fields
function startEdit() {
  error.value = ''
  message.value = ''
  editing.value = true
}

// lock the fields again and throw away anything typed but not saved
function cancelEdit() {
  editing.value = false
  fillForm()
}

async function submit() {
  error.value = ''
  message.value = ''

  const body = { name: form.value.name, phone: form.value.phone }

  // entry exists -> change it, otherwise create it
  const res = mine.value
    ? await api(`/records/${mine.value.id}`, 'PATCH', body)
    : await api('/records', 'POST', body)

  if (res.success) {
    message.value = mine.value ? 'Data updated' : 'Data saved'
    await loadMine()
  } else {
    error.value = res.error || 'Could not save your data'
  }
}

async function removeMine() {
  error.value = ''
  message.value = ''

  // ask first, so a stray click doesn't delete anything
  if (!confirm('Delete your data?')) return

  const res = await api(`/records/${mine.value.id}`, 'DELETE')
  if (res.success) {
    message.value = 'Data deleted'
    await loadMine()
  } else {
    error.value = res.error || 'Could not delete your data'
  }
}

onMounted(async () => {
  // Make sure we know who is logged in before showing the page
  if (!auth.loaded) await loadUser()
  if (!auth.user) {
    router.push('/login')
    return
  }
  await loadMine()
})
</script>

<template>
  <h2>My data</h2>
  <p v-if="!mine">You haven't saved any data yet.</p>

  <form @submit.prevent="submit">
    <input v-model="form.name" placeholder="Name" :disabled="!canType" required />
    <input v-model="form.phone" placeholder="Phone number" :disabled="!canType" required />
    <div>
      <!-- nothing saved yet: just Save -->
      <button v-if="!mine" key="create" type="submit">Save</button>

      <!-- viewing a saved entry: Edit -->
      <button v-else-if="!editing" key="edit" type="button" @click="startEdit">Edit</button>

      <!-- editing: Save + Cancel -->
      <template v-else>
        <button key="save" type="submit">Save</button>
        <button key="cancel" type="button" @click="cancelEdit">Cancel</button>
      </template>

      <!-- Delete is available whenever an entry exists -->
      <button v-if="mine" type="button" @click="removeMine">Delete</button>
    </div>
  </form>

  <p v-if="message" style="color: #9caf88">{{ message }}</p>
  <p v-if="error" style="color: #d98b8b">{{ error }}</p>
</template>
