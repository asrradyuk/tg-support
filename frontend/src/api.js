const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const tg = window.Telegram?.WebApp;

function authHeaders() {
  if (tg?.initData) return { Authorization: `tma ${tg.initData}` };
  const dev = import.meta.env.VITE_DEV_OPERATOR;
  return dev ? { "X-Dev-Operator": dev } : {};
}

async function req(path, options = {}) {
  const res = await fetch(BASE + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `HTTP ${res.status}`);
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  listChats: (status) => req("/chats" + (status ? `?status=${status}` : "")),
  getChat: (id, after = 0) => req(`/chats/${id}?after=${after}`),
  claim: (id) => req(`/chats/${id}/claim`, { method: "POST" }),
  release: (id) => req(`/chats/${id}/release`, { method: "POST" }),
  close: (id) => req(`/chats/${id}/close`, { method: "POST" }),
  send: (id, text) =>
    req(`/chats/${id}/messages`, { method: "POST", body: JSON.stringify({ text }) }),
};

export function me() {
  return tg?.initDataUnsafe?.user?.id ?? Number(import.meta.env.VITE_DEV_OPERATOR);
}
