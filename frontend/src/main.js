// =================================================================================================================================
//                                                      MAIN.JS
// =================================================================================================================================

// the first file that runs when the page loads
// it builds the Vue app from its parts and attaches it to the page
// it has no logic of its own, it only connects things that are defined elsewhere

// it starts the Vue app and plugs in the router

// =================================================================================================================================

// WHAT HAPPENS WHEN THE PAGE LOADS?
// 1. The browser opens `index.html`. It contains an empty box `<div id="app">` and a line that loads `main.js`.
// 2. `main.js` creates the app with `App.vue` as its top-level component.
// 3. It plugs in the router. This means every component can now show the current page and move between pages, so 
//    `<router-view/>` and `router.push('/login')` work.
// 4. It mounts the app into the empty box. At this point `Vue` draws the interface into the page.
// 5. `App.vue` then runs its startup code, which asks the backend who is logged in. The router picks the page that matches the URL.

// =================================================================================================================================

import { createApp } from 'vue'                 // createApp is vue's way of starting an application
import './style.css'                            // importing it here is what makes the browser apply it to every page
import App from './App.vue'                     // the root component which holds navigation bar and the spot where pages appear
import router from './router'                   // the table that maps URLs such as `/login` to pages

// the path `./router` resolves to `router/index.js`.

createApp(App).use(router).mount('#app')
