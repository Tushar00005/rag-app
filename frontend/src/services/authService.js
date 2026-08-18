import api from './api'

export async function registerUser({ name, email, password, confirmPassword }) {
  const { data } = await api.post('/auth/register', {
    name,
    email,
    password,
    confirm_password: confirmPassword,
  })
  return data
}

export async function loginUser({ email, password }) {
  const { data } = await api.post('/auth/login', { email, password })
  return data
}

export async function logoutUser() {
  try {
    await api.post('/auth/logout')
  } catch {
    // Ignore network errors on logout — we clear local state regardless.
  }
}

export async function fetchCurrentUser() {
  const { data } = await api.get('/auth/me')
  return data
}
