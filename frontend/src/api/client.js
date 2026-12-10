const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore json parse error
    }
    throw new Error(message);
  }

  if (res.status === 204) {
    return null;
  }
  return res.json();
}

export const api = {
  health: () => request("/api/health"),
  generateNotes: (url, preferredLanguage = "en", forceRefresh = false) =>
    request("/api/notes/generate", {
      method: "POST",
      body: JSON.stringify({
        url,
        preferred_language: preferredLanguage,
        force_refresh: forceRefresh,
      }),
    }),
  listNotes: () => request("/api/notes"),
  getNote: (id) => request(`/api/notes/${id}`),
  deleteNote: (id) => request(`/api/notes/${id}`, { method: "DELETE" }),
  searchNotes: (query, limit = 5) =>
    request("/api/notes/search", {
      method: "POST",
      body: JSON.stringify({ query, limit }),
    }),
  getPdfDownloadUrl: (id) => `${API_BASE}/api/notes/${id}/pdf`,
};
