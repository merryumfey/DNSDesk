# DNSDesk Frontend
Vue 3 + Vite single-page app for DNSDesk. It talks to the FastAPI backend with plain `fetch` and relative URLs (`/api/v1/...`). It holds no secrets and does no cryptography.
## Requirements
- Node.js 18 or newer (tested with Node 26) and npm
- The DNSDesk backend running on `127.0.0.1:8000` (see the backend README)
## How this frontend was created
Run these from the repo root (the folder that contains `backend`).
1. Create the Vite + Vue project (answer **No** to the optional Vite DevTools and to “install and start now”):
```bash
npm create vite@latest frontend -- --template vue
```
2.	Install the packages, including the router:
```bash
cd frontend
npm install
npm install vue-router
```
3.	Add the dev proxy in `vite.config.js` so relative `/api` URLs reach the backend:
```js
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      // forward every /api request to the FastAPI backend (dev only)
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
```
4.	Create the folders and empty files, and remove the demo component:
```bash
mkdir -p src/views src/router
touch src/api.js src/auth.js src/router/index.js
touch src/views/LoginView.vue src/views/RegisterView.vue src/views/ChangePasswordView.vue src/views/RecordsView.vue
rm -f src/components/HelloWorld.vue
```
5.	Fill in the files in this order: `src/api.js`, `src/router/index.js`, `src/main.js`, `src/auth.js`, `src/App.vue`, then the four views.
6.	Check the proxy before building pages (backend must be running):
```bash
npm run dev
curl http://localhost:5173/api/v1/health      # on a different terminal window
```
The response should be the backend’s health JSON with  database: true .
## Install and run (development)
```bash
cd frontend
npm install
npm run dev             # to run
```
Open http://localhost:5173. In development, Vite forwards every `/api` request to `http://127.0.0.1:8000` (see `vite.config.js`), so the browser only ever talks to one origin and no CORS setup is needed.
## Project structure
```
frontend/
  index.html               page shell that loads the app
  vite.config.js           dev server port 5173 + /api proxy
  src/
    main.js                creates the Vue app and plugs in the router
    App.vue                top navigation bar + current page
    api.js                 fetch helper for all backend calls
    auth.js                shared login state (who is logged in)
    router/index.js        URL -> page mapping
    views/
      LoginView.vue
      RegisterView.vue
      ChangePasswordView.vue
      RecordsView.vue      DNS record form + list of stored records
```
## How it works
- **API helper (`src/api.js`)**: every call goes through `api(path, method, body)`. It prefixes `/api/v1`, sends the cookie with `credentials: 'include'`, and returns `{ status, success, data, error }`, which matches the backend's response format.
- **Authentication**: the backend sets the JWT in an HttpOnly cookie, so JavaScript cannot read it. The frontend asks `GET /api/v1/auth/me` to learn the current user and role, and keeps the result in `src/auth.js`.
- **Records form**: fields are name, type (A, AAAA, CNAME, MX), value, TTL and priority. Priority is shown and sent only for MX records, because the backend rejects it for other types.
- **Protected page**: if `/auth/me` or the records request shows the user is not logged in (401), the app redirects to `/login`.
- **Page refresh**: the router uses clean URLs (`/login`). On the VM, Nginx uses `try_files $uri /index.html` so refreshing a page still works.
## Security notes
- No secrets, tokens or encryption keys are stored in the frontend.
- The cookie's `Secure` flag is controlled by `COOKIE_SECURE` in the backend `.env` (false on plain HTTP, true in Phase 3).
- `node_modules/` and `dist/` are not committed.
## Manual test checklist
1. Register a new user, then log in with a wrong password (error shown) and the right one (redirect to Records).
2. Add an A record and an MX record; both appear in the table.
3. Refresh the page; the session and records remain.
4. Change the password; log out; the Records page redirects to Login.
