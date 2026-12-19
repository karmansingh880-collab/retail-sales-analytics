// ui.js — small DOM helpers. Text is always set with textContent (no innerHTML).

// Creates an element with an optional class and text.
export function el(tag, className = "", text = "") {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== "") node.textContent = text;
  return node;
}

// Shows a toast for 4 seconds. type: success, error or info.
export function showToast(text, type = "info") {
  const box = document.getElementById("toasts");
  const toast = el("div", `toast toast-${type}`, text);
  box.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

// Formats a number as rupees, e.g. Rs. 1,23,456.00.
export function money(value) {
  return "Rs. " + Number(value).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

// Shows an error toast for a failed request.
export function reportError(error) {
  showToast(error.message || "Something went wrong.", "error");
}

// Fills a <select> with {value, label} options, keeping a first placeholder option.
export function fillSelect(select, placeholder, options) {
  select.replaceChildren(new Option(placeholder, ""));
  for (const option of options) select.appendChild(new Option(option.label, option.value));
}

// Builds a labelled form field and returns {wrap, input}.
export function field(label, input) {
  const wrap = el("div", "field");
  const text = el("label", "", label);
  input.id = input.id || `f-${label.toLowerCase().replace(/\W+/g, "-")}`;
  text.htmlFor = input.id;
  wrap.append(text, input);
  return wrap;
}

// Creates an <input> with the given type and attributes.
export function input(type, attrs = {}) {
  const node = el("input");
  node.type = type;
  Object.assign(node, attrs);
  return node;
}
