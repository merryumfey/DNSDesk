// =================================================================================================================================
//                                                      INDEX.JS (ROUTER)
// =================================================================================================================================

// it decides which page appears for each URL
// it lets the app behave like several pages while the browser only ever loads one HTML page

// the app is a single-page app, so the browser loads `index.html` once
// without a router, the address bar would always show one URL and we'd have no way to show different pages
// the router watches the URL and tells `<router-view/>` in `App.vue` which view to display
// when you click a `router-link`, it changes the URL and swaps the view without contacting the server for a new page

// =================================================================================================================================

import { createRouter, createWebHistory } from 'vue-router'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import ChangePasswordView from '../views/ChangePasswordView.vue'
import RecordsView from '../views/RecordsView.vue'
import MyDnsRecordsView from '../views/MyDnsRecordsView.vue'
import MyDataView from '../views/MyDataView.vue'
import UserDataView from '../views/UserDataView.vue'
import SearchView from '../views/SearchView.vue'

const routes = [
  { path: '/', redirect: '/records' },
  { path: '/login', component: LoginView },
  { path: '/register', component: RegisterView },
  { path: '/change-password', component: ChangePasswordView },
  { path: '/records', component: RecordsView },
  { path: '/search', component: SearchView },
  { path: '/my-dns-records', component: MyDnsRecordsView },
  { path: '/my-data', component: MyDataView },
  { path: '/user-data', component: UserDataView },
]

// createWebHistory gives clean URLs like `/login` (Nginx try_files handles refresh)
// on refresh the browser asks the server for the file `/login`, which doesn't exist, so Nginx must fall back to index.html
export default createRouter({
  history: createWebHistory(),
  routes,
})
