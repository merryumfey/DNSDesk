// =================================================================================================================================
//                                                      AUTH.JS
// =================================================================================================================================

// it is the frontend’s memory of who is logged in 
// it holds that answer in one place, so the header and every page can use it

// the JWT lives in an HttpOnly cookie, so your JavaScript can’t read it
// it means the frontend can’t look at a token and tell who you are
// the only way to know is to ask the backend, and this file stores the answer

// =================================================================================================================================

// The `auth` object has two fields:
// 1. user:  `null` when nobody is logged in
//            after a successful check it holds what `/auth/me` returned, which for you is the email and role
// 2. loaded: starts `false`, it becomes `true` once the backend has answered at least once, whether the answer was 
//            “logged in” or “not logged in”


// WHY DOES `loaded` EXIST?
// When you refresh the page, `user` starts as `null` even though you’re logged in, because the check hasn’t finished yet. 
// If a page treated `null` as “logged out”, it would send you to login on every refresh. 
// `loaded` tells the page whether  null  means “not logged in” or only “not asked yet”.


// The object is made reactive. Vue watches it, and when a field changes, everything on screen that shows it updates on its own.
// When  user  goes from  null  to your account, the navigation bar switches from “Login / Register” to your email, role and 
// Logout button, without any page code touching the header.

// =================================================================================================================================

import { reactive } from 'vue'
import { api } from './api'

// auth object
export const auth = reactive({
  user: null,      // whatever /auth/me returns (email, role, ...) or null if logged out
  loaded: false,   // true once we've asked the backend at least once
})

// asks the backend `GET /auth/me`
// if the cookie is valid, the backend returns your details and they are stored in `user`
// if not, you get a 401 and `user` stays `null`
// either way `loaded` becomes `true`
export async function loadUser() {
  const res = await api('/auth/me')
  auth.user = res.success ? res.data : null
  auth.loaded = true
}

// empties `user` without contacting the backend
// it runs after logout
// the backend has already cleared the cookie, so this just makes the screen match
export function clearUser() {
  auth.user = null
}
