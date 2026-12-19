// customers.js — customers page configuration.

import { startMasterPage } from "./master-page.js";

startMasterPage({
  page: "customers",
  listPath: "/api/customers",
  idKey: "customer_id",
  addLabel: "Add customer",
  addedMessage: "Customer added.",
  deletedMessage: "Customer deleted.",
  empty: "No customers yet.",
  confirmText: (c) => `Delete customer "${c.full_name}"?`,
  fields: [
    { name: "full_name", label: "Full name", type: "text" },
    { name: "email", label: "Email", type: "email" },
    { name: "city", label: "City", type: "text" },
    { name: "state", label: "State", type: "text" },
  ],
  toBody: (v) => v,
  columns: [
    { title: "Name", format: (c) => c.full_name },
    { title: "Email", format: (c) => c.email },
    { title: "City", className: "city", format: (c) => c.city },
    { title: "State", className: "city", format: (c) => c.state },
  ],
});
