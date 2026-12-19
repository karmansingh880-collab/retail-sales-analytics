// api.js — fetch wrapper, token storage, and 401 handling shared by every page.

const TOKEN_KEY = "retail_token";
const USER_KEY = "retail_user";

// Error carrying the HTTP status so pages can react to 403 or 409.
export class ApiError extends Error {
  // Stores the message and status code.
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

// Returns the saved login token (or null).
export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

// Returns the saved user {email, role} (or null).
export function getUser() {
  const raw = localStorage.getItem(USER_KEY);
  return raw ? JSON.parse(raw) : null;
}

// Saves the token and user after a successful login.
export function saveSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

// Forgets the login.
export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

// Sends the user to the login page.
export function goToLogin() {
  window.location.href = "/login.html";
}

// Builds the request headers, adding the Bearer token when logged in.
function buildHeaders(extra = {}) {
  const headers = { "Content-Type": "application/json", ...extra };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

// Reads the server's {message} (or a default) from an error response.
async function errorMessage(response) {
  const body = await response.json().catch(() => ({}));
  return body.message || `Request failed (${response.status})`;
}

// Calls the API and returns parsed JSON; a 401 outside login clears the session and redirects.
export async function apiFetch(path, options = {}) {
  const response = await fetch(path, { ...options, headers: buildHeaders(options.headers) });
  if (response.status === 401 && path !== "/api/auth/login") {
    clearSession();
    goToLogin();
  }
  if (!response.ok) throw new ApiError(await errorMessage(response), response.status);
  return response.json();
}

// Downloads a file from a protected URL (a plain link cannot send the token).
export async function downloadFile(path, filename) {
  const response = await fetch(path, { headers: buildHeaders() });
  if (!response.ok) throw new ApiError(await errorMessage(response), response.status);
  const url = URL.createObjectURL(await response.blob());
  const link = Object.assign(document.createElement("a"), { href: url, download: filename });
  link.click();
  URL.revokeObjectURL(url);
}
