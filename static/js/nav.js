// nav.js — the shared header, the login guard, and role checks. Every page calls startPage().

import { apiFetch, clearSession, getToken, getUser, goToLogin, saveSession } from "./api.js";
import { el } from "./ui.js";

const LINKS = [
  { href: "/dashboard.html", label: "Dashboard", page: "dashboard", roles: ["owner"] },
  { href: "/sales.html", label: "Sales", page: "sales", roles: ["owner", "staff"] },
  { href: "/products.html", label: "Products", page: "products", roles: ["owner", "staff"] },
  { href: "/customers.html", label: "Customers", page: "customers", roles: ["owner", "staff"] },
];

// Builds the nav links this role may open, marking the current page.
function buildNav(user, currentPage) {
  const nav = el("nav", "nav");
  for (const link of LINKS.filter((l) => l.roles.includes(user.role))) {
    const anchor = el("a", link.page === currentPage ? "active" : "", link.label);
    anchor.href = link.href;
    nav.appendChild(anchor);
  }
  return nav;
}

// Builds the "email [ROLE] Logout" box.
function buildUserBox(user) {
  const box = el("div", "user-box");
  const logout = el("button", "btn btn-light", "Logout");
  logout.type = "button";
  logout.addEventListener("click", () => {
    clearSession();
    goToLogin();
  });
  box.append(el("span", "", user.email), el("span", "role-badge", user.role), logout);
  return box;
}

// Draws the header into <header id="site-header">.
function renderHeader(user, currentPage) {
  const header = document.getElementById("site-header");
  header.className = "site-header";
  const inner = el("div", "header-inner");
  inner.append(el("span", "brand", "Retail Sales Analytics"), buildNav(user, currentPage), buildUserBox(user));
  header.replaceChildren(inner);
}

// Confirms the saved token is still valid and returns the user.
async function currentUser() {
  const user = await apiFetch("/api/auth/me");
  saveSession(getToken(), user);
  return user;
}

// A promise that never finishes, so the page code stops while the browser redirects.
function stopPage() {
  return new Promise(() => {});
}

// Guards a page: logs in again if needed, redirects wrong roles, draws the header, returns the user.
export async function startPage(currentPage, allowedRoles) {
  if (!getToken() || !getUser()) {
    goToLogin();
    return stopPage();
  }
  const user = await currentUser();
  if (!allowedRoles.includes(user.role)) {
    window.location.href = "/sales.html";
    return stopPage();
  }
  renderHeader(user, currentPage);
  return user;
}
