const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return response.json();
}

export const api = {
  listDrafts: (status = '') => request(`/admin/drafts${status ? `?status=${status}` : ''}`),
  updateDraft: (id, data) => request(`/admin/drafts/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
  approveDraft: (id) => request(`/admin/drafts/${id}/approve`, { method: 'POST', body: JSON.stringify({ approved_by: 'admin' }) }),
  rejectDraft: (id, reason = '') => request(`/admin/drafts/${id}/reject`, { method: 'POST', body: JSON.stringify({ reason }) }),
  submitForward: (data) => request('/webhooks/whatsapp/forwarded', { method: 'POST', body: JSON.stringify(data) }),
};
