import client from './client'

// ─── Claims CRUD ──────────────────────────────────────────────────────────────

export async function listClaims(params = {}) {
  const { data } = await client.get('/claims', { params })
  return data
}

export async function getClaim(id) {
  const { data } = await client.get(`/claims/${id}`)
  return data
}

export async function createClaim(payload) {
  const { data } = await client.post('/claims', payload)
  return data
}

export async function updateClaim(id, payload) {
  const { data } = await client.put(`/claims/${id}`, payload)
  return data
}

export async function deleteClaim(id) {
  await client.delete(`/claims/${id}`)
}

// ─── Images ───────────────────────────────────────────────────────────────────

export async function uploadImage(claimId, formData) {
  const { data } = await client.post(`/claims/${claimId}/images`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function deleteImage(claimId, imageId) {
  await client.delete(`/claims/${claimId}/images/${imageId}`)
}

// ─── Dashboard stats ──────────────────────────────────────────────────────────

export async function getDepartmentStats() {
  const { data } = await client.get('/claims/stats/departments')
  return data
}

// ─── 8D Machine ───────────────────────────────────────────────────────────────

export async function get8DStatus(claimId) {
  const { data } = await client.get(`/8d/${claimId}/status`)
  return data
}

export async function advance8DStep(claimId, payload) {
  const { data } = await client.post(`/8d/${claimId}/advance`, payload)
  return data
}

export async function requestExtension(claimId, payload) {
  const { data } = await client.post(`/8d/${claimId}/extension`, payload)
  return data
}

// ─── Notifications ────────────────────────────────────────────────────────────

export async function getMyNotifications(unreadOnly = false) {
  const { data } = await client.get('/8d/notifications/me', {
    params: { unread_only: unreadOnly },
  })
  return data
}

export async function markAllRead() {
  await client.patch('/8d/notifications/read-all')
}

// ─── PDF ──────────────────────────────────────────────────────────────────────

export function getPdfUrl(claimId) {
  return `/api/pdf/${claimId}/download`
}
