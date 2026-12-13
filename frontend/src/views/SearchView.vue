<script setup>
import { ref } from 'vue'

// What the user typed, the results, and UI state
const query = ref('')
const answers = ref([])
const kind = ref('')        // 'forward' or 'reverse', shown to the user
const error = ref('')
const searched = ref(false) // so "no results" only shows after a search
const loading = ref(false)

// Looks like an IP? IPv4 is 4 numbers with dots; IPv6 contains colons.
function looksLikeIp(text) {
  const ipv4 = /^(\d{1,3}\.){3}\d{1,3}$/
  return ipv4.test(text) || text.includes(':')
}

async function search() {
  const text = query.value.trim()
  if (!text) return

  error.value = ''
  answers.value = []
  searched.value = false
  loading.value = true

  // IP typed -> reverse lookup (find names). Name typed -> forward lookup (find IPs).
  kind.value = looksLikeIp(text) ? 'reverse' : 'forward'
  const params = new URLSearchParams({ kind: kind.value })
  if (kind.value === 'reverse') params.set('ip', text)
  else params.set('name', text)

  try {
    // Relative URL: Vite proxy in dev, Nginx on the VMs
    const res = await fetch(`/api/v1/dns/resolve?${params}`)
    const body = await res.json()

    if (body.success) {
      answers.value = body.data.answers
    } else {
      error.value = body.error  // e.g. "No matching DNS records"
    }
  } catch (e) {
    error.value = 'Could not reach the server.'
  } finally {
    loading.value = false
    searched.value = true
  }
}
</script>

<template>
  <div class="card">
    <h2>DNS Search</h2>
    <p>Enter a domain name to find its IP, or an IP to find its domain name.</p>

    <!-- Enter key also submits because this is a form -->
    <form @submit.prevent="search" class="search-form">
      <input v-model="query" placeholder="example.com or 93.184.216.34" />
      <button type="submit" :disabled="loading">
        {{ loading ? 'Searching...' : 'Search' }}
      </button>
    </form>

    <p v-if="error" class="error">{{ error }}</p>

    <!-- "results" adds the gap under the Search button -->
    <div v-if="answers.length" class="table-wrap results">
      <p>{{ kind === 'reverse' ? 'Reverse lookup' : 'Forward lookup' }}</p>
      <table>
        <thead>
          <tr><th>Name</th><th>Type</th><th>IP address</th><th>TTL</th></tr>
        </thead>
        <tbody>
          <!-- key uses the id internally; it is never displayed -->
          <tr v-for="r in answers" :key="r.id">
            <td>{{ r.name }}</td>
            <td>{{ r.type }}</td>
            <td>{{ r.value }}</td>
            <td>{{ r.ttl }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
/* Space between the Search button and the results table */
.results {
  margin-top: 1.25rem;
}

/* Label above the table gets its own padding so it doesn't touch the border */
.results > p {
  margin: 0;
  padding: 0.75rem 1rem;
}
</style>
