import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "http://localhost:8000";

export function getToken() {
  return localStorage.getItem("aether_token");
}

export function setToken(token) {
  if (token) {
    localStorage.setItem("aether_token", token);
  } else {
    localStorage.removeItem("aether_token");
  }
}

export function getUser() {
  const user = localStorage.getItem("aether_user");
  try {
    return user ? JSON.parse(user) : null;
  } catch (_) {
    return null;
  }
}

export function setUser(user) {
  if (user) {
    localStorage.setItem("aether_user", JSON.stringify(user));
  } else {
    localStorage.removeItem("aether_user");
  }
}

export async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {})
  };

  const url = path.startsWith("http") ? path : `${BACKEND_URL}${path}`;
  const response = await fetch(url, {
    ...options,
    headers
  });

  if (response.status === 401) {
    // Auth failure: clear token and redirect/prompt user
    setToken(null);
    setUser(null);
    window.dispatchEvent(new CustomEvent("aether_unauthorized"));
  }

  return response;
}

export async function apiGet(path) {
  try {
    const res = await request(path, { method: "GET" });
    if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);
    return await res.json();
  } catch (err) {
    console.error(`API GET ${path} failed:`, err);
    throw err;
  }
}

export async function apiPost(path, body) {
  try {
    const res = await request(path, {
      method: "POST",
      body: JSON.stringify(body)
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      // Pydantic 422 errors come as an array in `detail`
      let message;
      if (Array.isArray(errData.detail)) {
        message = errData.detail.map(e => e.msg || JSON.stringify(e)).join("; ");
      } else {
        message = errData.detail || `HTTP error! status: ${res.status}`;
      }
      throw new Error(message);
    }
    return await res.json();
  } catch (err) {
    console.error(`API POST ${path} failed:`, err);
    throw err;
  }
}

export async function apiPut(path, body) {
  try {
    const res = await request(path, {
      method: "PUT",
      body: JSON.stringify(body)
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `HTTP error! status: ${res.status}`);
    }
    return await res.json();
  } catch (err) {
    console.error(`API PUT ${path} failed:`, err);
    throw err;
  }
}

export async function apiDelete(path) {
  try {
    const res = await request(path, { method: "DELETE" });
    if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);
    return res.status === 204 ? null : await res.json();
  } catch (err) {
    console.error(`API DELETE ${path} failed:`, err);
    throw err;
  }
}
