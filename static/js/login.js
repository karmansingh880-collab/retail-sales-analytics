// login.js — the login page: sends email and password, stores the JWT, opens the right page.

import { apiFetch, getToken, getUser, saveSession } from "./api.js";

// Returns the first page each role should see.
function homeFor(role) {
  return role === "owner" ? "/dashboard.html" : "/sales.html";
}

// Shows or hides the red error line under the form.
function showError(message) {
  const box = document.getElementById("login-error");
  box.textContent = message;
  box.classList.toggle("hidden", !message);
}

// Sends the credentials; on success saves the session and redirects.
async function submitLogin(email, password) {
  const data = await apiFetch("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  saveSession(data.access_token, data.user);
  window.location.href = homeFor(data.user.role);
}

// Handles the form submit: basic checks, then the request.
async function onSubmit(event) {
  event.preventDefault();
  showError("");
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;
  if (!email || !password) return showError("Enter your email and password.");
  const button = event.target.querySelector("button");
  button.disabled = true;
  try {
    await submitLogin(email, password);
  } catch (error) {
    showError(error.message);
    button.disabled = false;
  }
}

// Skips the form when a session already exists.
function init() {
  const user = getUser();
  if (getToken() && user) {
    window.location.href = homeFor(user.role);
    return;
  }
  document.getElementById("login-form").addEventListener("submit", onSubmit);
}

init();
