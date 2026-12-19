// sales-form.js — the "record a sale" form (staff and owners).

import { apiFetch } from "./api.js";
import { el, field, fillSelect, input, money, reportError, showToast } from "./ui.js";

// Builds the form controls and returns them by name.
function buildControls(customers, products) {
  const customer = el("select");
  const product = el("select");
  fillSelect(customer, "Choose customer", customers.map((c) => ({ value: c.customer_id, label: c.full_name })));
  fillSelect(product, "Choose product", products.map((p) => ({ value: p.product_id, label: `${p.product_name} (${money(p.unit_price)})` })));
  return {
    customer, product,
    quantity: input("number", { min: 1, value: 1 }),
    discount: input("number", { min: 0, max: 100, step: 1, value: 0 }),
    date: input("date", { value: new Date().toISOString().slice(0, 10) }),
    payment: input("text", { value: "Cash", maxLength: 30 }),
  };
}

// Reads the controls into the JSON body the API expects (discount % -> fraction).
function toBody(c) {
  return {
    customer_id: c.customer.value, product_id: c.product.value, quantity: c.quantity.value,
    discount_rate: Number(c.discount.value) / 100, sale_date: c.date.value, payment_method: c.payment.value,
  };
}

// Sends the sale; the server takes the price from the product table.
async function submitSale(controls, onSaved) {
  if (!controls.customer.value || !controls.product.value) {
    showToast("Choose a customer and a product.", "error");
    return;
  }
  try {
    await apiFetch("/api/sales", { method: "POST", body: JSON.stringify(toBody(controls)) });
    showToast("Sale recorded.", "success");
    await onSaved();
  } catch (error) {
    reportError(error);
  }
}

// Draws the form into the host; onSaved reloads the table.
export function renderSaleForm(host, customers, products, onSaved) {
  const c = buildControls(customers, products);
  const button = el("button", "btn", "Record sale");
  button.type = "button";
  button.addEventListener("click", () => submitSale(c, onSaved));
  const row = el("div", "row");
  row.append(field("Customer", c.customer), field("Product", c.product), field("Quantity", c.quantity),
    field("Discount %", c.discount), field("Date", c.date), field("Payment", c.payment), button);
  host.replaceChildren(el("h2", "", "Record a sale"), row,
    el("div", "form-hint", "The unit price is taken from the product list."));
}
