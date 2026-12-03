// Thin wrapper around the backend API. Every error becomes an Error with .code and a readable message.
async function request(method, url, body) {
  let res;
  try {
    res = await fetch(url, {
      method, headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    const e = new Error("Cannot reach the RankSight server. Is the backend running?");
    e.code = "network"; throw e;
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const e = new Error(data?.error?.message || `Request failed (HTTP ${res.status})`);
    e.code = data?.error?.code || `http_${res.status}`; e.status = res.status; throw e;
  }
  return data;
}

export const api = {
  health: () => request("GET", "/api/health"),
  start: (url, opts = {}) => request("POST", "/api/audits", { url, ...opts }),
  status: (id, since = 0) => request("GET", `/api/audits/${id}/status?since=${since}`),
  report: (id) => request("GET", `/api/audits/${id}`),
  history: () => request("GET", "/api/audits"),
  project: (id, issue_ids) => request("POST", `/api/audits/${id}/projection`, { issue_ids }),
  aiFix: (id, iid) => request("POST", `/api/audits/${id}/issues/${iid}/ai`),
  compare: (a, b) => request("GET", `/api/compare?a=${a}&b=${b}`),
};
