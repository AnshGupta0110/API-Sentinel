import os
from flask import Flask, request, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity, get_jwt, verify_jwt_in_request
)
from datetime import timedelta
from functools import wraps

from database import db, init_db
from models import User, Product, Order

app = Flask(__name__)

# Initialize DB from env
init_db(app)

# JWT config
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "testjwt")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=2)

jwt = JWTManager(app)


# -------------------------------
# Decorators
# -------------------------------
def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        claims = get_jwt()
        if claims.get("role") != "admin":
            return jsonify({"msg": "admin required"}), 403
        return fn(*args, **kwargs)
    return wrapper


# -------------------------------
# Health
# -------------------------------
@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# -------------------------------
# Auth
# -------------------------------
@app.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")
    role = data.get("role", "user")  # default role
    admin_secret = os.getenv("ADMIN_SECRET", "supersecret")

    if not username or not password:
        abort(400, description="username and password required")

    if User.query.filter_by(username=username).first():
        return jsonify({"msg": "user exists"}), 409

    # ✅ Handle admin creation
    if role == "admin":
        if data.get("admin_secret") != admin_secret:
            return jsonify({"msg": "invalid admin secret"}), 403
    else:
        role = "user"

    u = User(username=username, role=role)
    u.set_password(password)
    db.session.add(u)
    db.session.commit()
    return jsonify({"msg": "created"}), 201


@app.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        abort(400, description="username and password required")

    u = User.query.filter_by(username=username).first()
    if not u or not u.check_password(password):
        return jsonify({"msg": "invalid credentials"}), 401

    token = create_access_token(
        identity=str(u.id),
        additional_claims={"username": u.username, "role": u.role}
    )
    return jsonify({"access_token": token}), 200


# -------------------------------
# Products
# -------------------------------
@app.route("/products", methods=["GET"])
def list_products():
    q = Product.query
    name = request.args.get("name")
    if name:
        q = q.filter(Product.name.ilike(f"%{name}%"))
    prods = q.all()
    return jsonify([p.to_dict() for p in prods])


@app.route("/products", methods=["POST"])
@admin_required
def create_product():
    data = request.get_json() or {}
    p = Product(
        name=data["name"],
        description=data.get("description"),
        price=data["price"],
        stock=data.get("stock", 0),
    )
    db.session.add(p)
    db.session.commit()
    return jsonify({"id": p.id}), 201


@app.route("/products/<int:pid>", methods=["PUT"])
@admin_required
def update_product(pid):
    p = Product.query.get_or_404(pid)
    data = request.get_json() or {}
    p.name = data.get("name", p.name)
    p.description = data.get("description", p.description)
    p.price = data.get("price", p.price)
    p.stock = data.get("stock", p.stock)
    db.session.commit()
    return jsonify({"msg": "updated"})


@app.route("/products/<int:pid>", methods=["DELETE"])
@admin_required
def delete_product(pid):
    p = Product.query.get_or_404(pid)
    db.session.delete(p)
    db.session.commit()
    return jsonify({"msg": "deleted"})


# -------------------------------
# Orders
# -------------------------------
@app.route("/orders", methods=["POST"])
@jwt_required()
def create_order():
    user_id = get_jwt_identity()
    data = request.get_json() or {}
    items = data.get("items", [])
    if not items:
        return jsonify({"msg": "no items"}), 400

    total = 0
    for it in items:
        prod = Product.query.get(it["product_id"])
        if not prod or prod.stock < it.get("qty", 1):
            return jsonify({"msg": "product unavailable"}), 400
        total += float(prod.price) * int(it.get("qty", 1))

    order = Order(user_id=int(user_id), total=total)
    db.session.add(order)

    for it in items:
        prod = Product.query.get(it["product_id"])
        prod.stock -= int(it.get("qty", 1))

    db.session.commit()
    return jsonify({"order_id": order.id, "total": float(order.total)}), 201


# -------------------------------
# Admin-only sample
# -------------------------------
@app.route("/admin/secret")
@admin_required
def admin_secret():
    return jsonify({"secret": "42"})


# -------------------------------
# Main
# -------------------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000, debug=True)
