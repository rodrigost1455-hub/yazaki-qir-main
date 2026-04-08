import client from './client'

export async function login(email, password) {
  const { data } = await client.post('/auth/login', { email, password })
  return data // { access_token, token_type, role, full_name }
}

export async function getMe() {
  const { data } = await client.get('/auth/me')
  return data
}

export async function register(payload) {
  const { data } = await client.post('/auth/register', payload)
  return data
}

export async function listUsers() {
  const { data } = await client.get('/auth/users')
  return data
}

export async function changeMyPassword(currentPassword, newPassword) {
  const { data } = await client.patch('/auth/me/password', {
    current_password: currentPassword,
    new_password: newPassword,
  })
  return data
}

export async function resetUserPassword(userId, newPassword) {
  const { data } = await client.patch(`/auth/users/${userId}/password`, {
    new_password: newPassword,
  })
  return data
}

export async function deactivateUser(userId) {
  const { data } = await client.patch(`/auth/users/${userId}/deactivate`)
  return data
}

export async function activateUser(userId) {
  const { data } = await client.patch(`/auth/users/${userId}/activate`)
  return data
}
