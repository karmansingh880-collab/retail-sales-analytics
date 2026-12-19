// products.js — products page configuration.

import { money } from "./ui.js";
import { startMasterPage } from "./master-page.js";

startMasterPage({
  page: "products",
  listPath: "/api/products",
  idKey: "product_id",
  addLabel: "Add product",
  addedMessage: "Product added.",
  deletedMessage: "Product deleted.",
  empty: "No products yet.",
  confirmText: (p) => `Delete product "${p.product_name}"?`,
  fields: [
    { name: "product_name", label: "Name", type: "text" },
    { name: "category", label: "Category", type: "text" },
    { name: "unit_price", label: "Unit price", type: "number", step: "0.01" },
  ],
  toBody: (v) => ({ ...v, unit_price: v.unit_price === "" ? null : Number(v.unit_price) }),
  columns: [
    { title: "Name", format: (p) => p.product_name },
    { title: "Category", format: (p) => p.category },
    { title: "Unit price", className: "num price", format: (p) => money(p.unit_price) },
  ],
});
