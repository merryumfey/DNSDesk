// =================================================================================================================================
//                                                      API.JS
// =================================================================================================================================

// the part of the frontend which talks to the backend: the only file calling `fetch`
// it is a small helper for calling our backend; every page uses this instead of raw fetch

// uses relative URLs only (Vite proxies `/api` in dev, Nginx does it on the VMs)
// an absolute URL names the server: `http://127.0.0.1:8000/api/v1/auth/login`
// a relative URL gives only the path: `/api/v1/auth/login`
// with a relative URL, the browser fills in the server itself 
// it uses the same address the page came from
// to make the code run on both the VMs and Vite, we use relative URLs instead of a fixed absolute

// =================================================================================================================================

export async function api(path, method = 'GET', body = null) {
  const options = {
    method,
    // Send the HttpOnly JWT cookie with every request
    credentials: 'include',
    headers: {},
  }

  if (body !== null) {
    options.headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(body)
  }

  const response = await fetch('/api/v1' + path, options)

  // backend always answers in the form {success, data, error}
  let json = null
  try {
    json = await response.json()
  } 
  // if the reply isn't JSON (e.g. Nginx 502 page), fake the same shape so pages don't crash.
  catch (e) {
    json = { success: false, data: null, error: 'Invalid response from server' }
  }

  return { status: response.status, ...json }
}
