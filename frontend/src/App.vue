<script setup>

// =================================================================================================================================
//                                                      APP.VUE
// =================================================================================================================================

// it is the frame around the whole app
// it stays on screen on every page, with the navigation bar on top
// the current page (login, records and so on) appears below it
// it also handles starting the login check and logging out

// =================================================================================================================================

// WHAT DOES IT DO WHEN THE APP OPENS?
// `onMounted(loadUser)` means “once this component is on screen, run `loadUser`”. 
// That asks the backend `/auth/me`, fills in `auth.user` if your cookie is valid, and sets `loaded` to true. 
// This is why a refresh keeps you logged in. The cookie survives the refresh, and the app asks who you are again.

// =================================================================================================================================


// app shell: top navigation bar + the current page below it
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from './api'
import { auth, loadUser, clearUser } from './auth'                

const router = useRouter()

// ask the backend who is logged in when the app first opens
onMounted(loadUser)

async function logout() {
  await api('/auth/logout', 'POST')
  clearUser()
  router.push('/login')
}

</script>

<template>
  <nav>
    <strong>DNSDesk</strong>

    <!-- Shown only when logged in -->
    <template v-if="auth.user">
      <router-link to="/records">Records</router-link>
      <router-link to="/change-password">Change password</router-link>
      <span>{{ auth.user.email }} ({{ auth.user.role }})</span>
      <button @click="logout">Logout</button>
    </template>

    <!-- Shown only when logged out -->
    <template v-else>
      <router-link to="/login">Login</router-link>
      <router-link to="/register">Register</router-link>
    </template>
  </nav>

  <main>
    <router-view />
  </main>
</template>

<style>
nav { display: flex; gap: 1rem; align-items: center; padding: 0.8rem 1rem; border-bottom: 1px solid #ccc; }
main { padding: 1rem; max-width: 700px; margin: 0 auto; text-align: left; }
</style>
