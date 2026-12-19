"""Products and customers. Staff may view; only owners create or delete."""

from flask import Blueprint, jsonify, request
from flask.typing import ResponseReturnValue

from backend.database import get_session
from backend.guards import require_roles
from backend.services import customers as customer_service
from backend.services import products as product_service

catalog_bp = Blueprint("catalog", __name__, url_prefix="/api")


# Lists products.
@catalog_bp.get("/products")
@require_roles("owner", "staff")
def list_products() -> ResponseReturnValue:
    return jsonify(product_service.list_products(get_session()))


# Lists the distinct product categories (for the filter).
@catalog_bp.get("/categories")
@require_roles("owner", "staff")
def list_categories() -> ResponseReturnValue:
    return jsonify(product_service.list_categories(get_session()))


# Lists customers.
@catalog_bp.get("/customers")
@require_roles("owner", "staff")
def list_customers() -> ResponseReturnValue:
    return jsonify(customer_service.list_customers(get_session()))


# Creates a product (201; 409 if the name exists).
@catalog_bp.post("/products")
@require_roles("owner")
def create_product() -> ResponseReturnValue:
    product_id = product_service.create_product(get_session(), request.get_json(silent=True))
    return jsonify({"message": "Product created", "product_id": product_id}), 201


# Creates a customer (201; 409 if the email exists).
@catalog_bp.post("/customers")
@require_roles("owner")
def create_customer() -> ResponseReturnValue:
    customer_id = customer_service.create_customer(get_session(), request.get_json(silent=True))
    return jsonify({"message": "Customer created", "customer_id": customer_id}), 201


# Deletes a product (404 unknown, 409 if it has sales).
@catalog_bp.delete("/products/<int:product_id>")
@require_roles("owner")
def delete_product(product_id: int) -> ResponseReturnValue:
    product_service.delete_product(get_session(), product_id)
    return jsonify({"message": "Product deleted", "product_id": product_id})


# Deletes a customer (404 unknown, 409 if they have sales).
@catalog_bp.delete("/customers/<int:customer_id>")
@require_roles("owner")
def delete_customer(customer_id: int) -> ResponseReturnValue:
    customer_service.delete_customer(get_session(), customer_id)
    return jsonify({"message": "Customer deleted", "customer_id": customer_id})
