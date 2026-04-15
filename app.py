import os
import uuid
from functools import wraps
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.utils import secure_filename
from sqlalchemy import text

from models import Order, OrderItem, Product, User, db, login_manager


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}


app = Flask(__name__)
app.config["SECRET_KEY"] = "replace-this-with-a-secure-key"
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{BASE_DIR / 'instance' / 'pharmacy.db'}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message_category = "error"


@app.context_processor
def inject_cart_count():
    cart = session.get("cart", {})
    count = sum(cart.values())
    return {"cart_count": count}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def is_uploaded_image(filename: str | None) -> bool:
    if not filename:
        return False
    if filename.startswith("http://") or filename.startswith("https://"):
        return False
    return True


def remove_uploaded_image(filename: str | None) -> None:
    if not is_uploaded_image(filename):
        return
    path = UPLOAD_FOLDER / filename
    if path.exists():
        path.unlink()


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("admin_login"))
        if not current_user.is_admin:
            flash("Admin access required.", "error")
            return redirect(url_for("index"))
        return view_func(*args, **kwargs)

    return wrapped


def get_cart_products():
    cart = session.get("cart", {})
    if not cart:
        return [], 0.0

    product_ids = [int(pid) for pid in cart.keys()]
    products = Product.query.filter(Product.id.in_(product_ids)).all()

    rows = []
    total = 0.0
    for product in products:
        qty = cart.get(str(product.id), 0)
        # Calculate discounted price
        discounted_price = product.price * (1 - product.discount / 100)
        subtotal = discounted_price * qty
        total += subtotal
        rows.append(
            {
                "product": product,
                "quantity": qty,
                "price": product.price,
                "discounted_price": discounted_price,
                "subtotal": subtotal,
            }
        )
    return rows, total


def deduct_order_stock(order: Order) -> None:
    for item in order.items:
        if item.product.stock < item.quantity:
            raise ValueError(f"Insufficient stock for {item.product.name}.")

    for item in order.items:
        item.product.stock -= item.quantity
    order.stock_deducted = True


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("products"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if len(name) < 2:
            flash("Name must be at least 2 characters.", "error")
            return render_template("register.html")
        if "@" not in email:
            flash("Enter a valid email address.", "error")
            return render_template("register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("register.html")
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "error")
            return render_template("register.html")

        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Registration successful.", "success")
        return redirect(url_for("products"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("products"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        login_user(user)
        flash("Welcome back!", "success")
        return redirect(url_for("products"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    session.pop("cart", None)
    flash("Logged out successfully.", "success")
    return redirect(url_for("index"))


@app.route("/products")
@login_required
def products():
    if current_user.is_admin:
        return redirect(url_for("admin_products"))

    query = Product.query
    q = request.args.get("q", "").strip()
    min_price = request.args.get("min_price", "").strip()
    max_price = request.args.get("max_price", "").strip()
    in_stock = request.args.get("in_stock", "")

    if q:
        query = query.filter(db.or_(Product.name.ilike(f"%{q}%"), Product.brand.ilike(f"%{q}%")))
    if min_price:
        try:
            query = query.filter(Product.price >= float(min_price))
        except ValueError:
            flash("Minimum price must be a number.", "error")
    if max_price:
        try:
            query = query.filter(Product.price <= float(max_price))
        except ValueError:
            flash("Maximum price must be a number.", "error")
    if in_stock == "1":
        query = query.filter(Product.stock > 0)

    products_list = query.order_by(Product.created_at.desc()).all()
    return render_template("products.html", products=products_list)


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("product_detail.html", product=product)


@app.route("/cart")
@login_required
def cart():
    if current_user.is_admin:
        flash("Admins cannot use the cart.", "error")
        return redirect(url_for("admin_dashboard"))

    rows, total = get_cart_products()
    return render_template("cart.html", rows=rows, total=total)

@app.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id):
    if current_user.is_admin:
        flash("Admins cannot place orders.", "error")
        return redirect(url_for("admin_dashboard"))

    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get("quantity", 1))

    if quantity < 1:
        quantity = 1
    if product.stock <= 0:
        flash("This product is out of stock.", "error")
        return redirect(url_for("products"))

    cart_data = session.get("cart", {})
    existing = cart_data.get(str(product_id), 0)
    new_qty = min(existing + quantity, product.stock)
    cart_data[str(product_id)] = new_qty

    session["cart"] = cart_data
    session.modified = True
    flash(f"Added {product.name} to cart. You can select more items before checkout.", "success")
    return redirect(request.referrer or url_for("products"))


@app.route("/cart/update/<int:product_id>", methods=["POST"])
@login_required
def update_cart(product_id):
    quantity = int(request.form.get("quantity", 1))
    cart_data = session.get("cart", {})

    product = Product.query.get_or_404(product_id)
    if quantity <= 0:
        cart_data.pop(str(product_id), None)
    else:
        cart_data[str(product_id)] = min(quantity, product.stock)

    session["cart"] = cart_data
    session.modified = True
    flash("Cart updated.", "success")
    return redirect(url_for("cart"))


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
@login_required
def remove_cart_item(product_id):
    cart_data = session.get("cart", {})
    cart_data.pop(str(product_id), None)
    session["cart"] = cart_data
    session.modified = True
    flash("Item removed from cart.", "success")
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    if current_user.is_admin:
        flash("Admins cannot checkout.", "error")
        return redirect(url_for("admin_dashboard"))

    rows, total = get_cart_products()
    if not rows:
        flash("Your cart is empty.", "error")
        return redirect(url_for("products"))

    if request.method == "POST":
        payment_mode = request.form.get("payment_mode", "Cash on Delivery")
        address = request.form.get("address", "").strip()
        prescription_file = request.files.get("prescription")

        prescription_filename = None
        if prescription_file and prescription_file.filename:
            if allowed_file(prescription_file.filename):
                ext = prescription_file.filename.rsplit(".", 1)[1].lower()
                prescription_filename = f"rx_{uuid.uuid4().hex}.{ext}"
                prescription_file.save(os.path.join(app.config["UPLOAD_FOLDER"], secure_filename(prescription_filename)))

        if not address:
            flash("Please provide a shipping address.", "error")
            return redirect(url_for("checkout"))

        status_text = "Pending Medical Approval" if prescription_filename else f"Placed ({payment_mode})"

        order = Order(
            user_id=current_user.id, 
            total_price=total,
            status=status_text,
            shipping_address=address,
            prescription_image=prescription_filename
        )
        db.session.add(order)
        db.session.flush()

        for row in rows:
            product = row["product"]
            quantity = row["quantity"]
            discounted_price = row["discounted_price"]

            if product.stock < quantity:
                db.session.rollback()
                flash(f"Insufficient stock for {product.name}.", "error")
                return redirect(url_for("cart"))
            item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=quantity,
                unit_price=discounted_price,
            )
            db.session.add(item)

        db.session.commit()
        session.pop("cart", None)
        flash("Order placed successfully.", "success")
        return redirect(url_for("invoice", order_id=order.id))

    return render_template("checkout.html", rows=rows, total=total)


@app.route("/orders")
@login_required
def orders():
    if current_user.is_admin:
        return redirect(url_for("admin_orders"))

    user_orders = (
        Order.query.filter_by(user_id=current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return render_template("orders.html", orders=user_orders)


@app.route("/invoice/<int:order_id>")
@login_required
def invoice(order_id):
    order = Order.query.get_or_404(order_id)
    if not current_user.is_admin and order.user_id != current_user.id:
        flash("You do not have access to this invoice.", "error")
        return redirect(url_for("orders"))

    subtotal = sum(item.unit_price * item.quantity for item in order.items)
    original_total = sum(item.product.price * item.quantity for item in order.items)
    discount_total = max(original_total - subtotal, 0.0)
    delivery_charge = 49.0
    gst_rate = 0.18
    gst_amount = round((subtotal + delivery_charge) * gst_rate, 2)
    total_due = round(subtotal + delivery_charge + gst_amount, 2)

    invoice_data = {
        "subtotal": subtotal,
        "original_total": original_total,
        "discount_total": discount_total,
        "delivery_charge": delivery_charge,
        "gst_rate": int(gst_rate * 100),
        "gst_amount": gst_amount,
        "total_due": total_due,
        "has_discount": discount_total > 0,
    }

    return render_template("invoice.html", order=order, invoice=invoice_data)


@app.route("/api/admin/analytics")
@admin_required
def admin_analytics():
    total_users = User.query.count()
    total_products = Product.query.count()
    total_orders = Order.query.count()
    revenue = db.session.query(db.func.sum(Order.total_price)).scalar() or 0
    return jsonify(
        {
            "total_users": total_users,
            "total_products": total_products,
            "total_orders": total_orders,
            "revenue": round(revenue, 2),
        }
    )


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email, is_admin=True).first()
        if not user or not user.check_password(password):
            flash("Invalid admin credentials.", "error")
            return render_template("admin/login.html")

        login_user(user)
        flash("Admin login successful.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("admin/login.html")


@app.route("/admin/logout")
@admin_required
def admin_logout():
    logout_user()
    flash("Admin logged out.", "success")
    return redirect(url_for("admin_login"))


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_products = Product.query.count()
    total_orders = Order.query.count()
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(6).all()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_products=total_products,
        total_orders=total_orders,
        recent_orders=recent_orders,
    )


@app.route("/admin/products")
@admin_required
def admin_products():
    query = Product.query
    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(db.or_(Product.name.ilike(f"%{q}%"), Product.brand.ilike(f"%{q}%")))
    products_list = query.order_by(Product.created_at.desc()).all()
    return render_template("admin/products.html", products=products_list)


@app.route("/admin/products/new", methods=["GET", "POST"])
@admin_required
def admin_product_create():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        brand = request.form.get("brand", "").strip()
        description = request.form.get("description", "").strip()
        salt_composition = request.form.get("salt_composition", "").strip()
        price_text = request.form.get("price", "").strip()
        stock_text = request.form.get("stock", "").strip()
        discount_text = request.form.get("discount", "0").strip()
        image_url = request.form.get("image_url", "").strip()
        image_file = request.files.get("image")

        if not name or not description:
            flash("Name and description are required.", "error")
            return render_template("admin/product_form.html", product=None)

        try:
            price = float(price_text)
            stock = int(stock_text)
            discount = float(discount_text)
            if price < 0 or stock < 0 or discount < 0 or discount > 100:
                raise ValueError
        except ValueError:
            flash("Price and stock must be valid non-negative values. Discount must be between 0 and 100.", "error")
            return render_template("admin/product_form.html", product=None)

        filename = None
        if image_url and (image_url.startswith("http://") or image_url.startswith("https://")):
            filename = image_url

        if image_file and image_file.filename:
            if not allowed_file(image_file.filename):
                flash("Image must be png, jpg, jpeg, webp, or gif.", "error")
                return render_template("admin/product_form.html", product=None)
            ext = image_file.filename.rsplit(".", 1)[1].lower()
            filename = f"{uuid.uuid4().hex}.{ext}"
            image_file.save(os.path.join(app.config["UPLOAD_FOLDER"], secure_filename(filename)))

        product = Product(
            name=name,
            brand=brand,
            description=description,
            salt_composition=salt_composition if salt_composition else None,
            price=price,
            stock=stock,
            discount=discount,
            image=filename,
        )
        db.session.add(product)
        db.session.commit()
        flash("Product created.", "success")
        return redirect(url_for("admin_products"))

    return render_template("admin/product_form.html", product=None)


@app.route("/admin/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_product_edit(product_id):
    product = Product.query.get_or_404(product_id)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        brand = request.form.get("brand", "").strip()
        description = request.form.get("description", "").strip()
        salt_composition = request.form.get("salt_composition", "").strip()
        price_text = request.form.get("price", "").strip()
        stock_text = request.form.get("stock", "").strip()
        discount_text = request.form.get("discount", "0").strip()
        image_url = request.form.get("image_url", "").strip()
        image_file = request.files.get("image")
        remove_image = request.form.get("remove_image") == "1"

        if not name or not description:
            flash("Name and description are required.", "error")
            return render_template("admin/product_form.html", product=product)

        try:
            price = float(price_text)
            stock = int(stock_text)
            discount = float(discount_text)
            if price < 0 or stock < 0 or discount < 0 or discount > 100:
                raise ValueError
        except ValueError:
            flash("Price and stock must be valid non-negative values. Discount must be between 0 and 100.", "error")
            return render_template("admin/product_form.html", product=product)

        product.name = name
        product.brand = brand
        product.description = description
        product.salt_composition = salt_composition if salt_composition else None
        product.price = price
        product.stock = stock
        product.discount = discount

        if remove_image and product.image:
            remove_uploaded_image(product.image)
            product.image = None

        if image_url and (image_url.startswith("http://") or image_url.startswith("https://")):
            remove_uploaded_image(product.image)
            product.image = image_url

        if image_file and image_file.filename:
            if not allowed_file(image_file.filename):
                flash("Image must be png, jpg, jpeg, webp, or gif.", "error")
                return render_template("admin/product_form.html", product=product)
            ext = image_file.filename.rsplit(".", 1)[1].lower()
            filename = f"{uuid.uuid4().hex}.{ext}"
            image_file.save(os.path.join(app.config["UPLOAD_FOLDER"], secure_filename(filename)))
            remove_uploaded_image(product.image)
            product.image = filename

        db.session.commit()
        flash("Product updated.", "success")
        return redirect(url_for("admin_products"))

    return render_template("admin/product_form.html", product=product)


@app.route("/admin/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def admin_product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    remove_uploaded_image(product.image)
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted.", "success")
    return redirect(url_for("admin_products"))


@app.route("/admin/orders", methods=["GET", "POST"])
@admin_required
def admin_orders():
    status_flow = [
        "Pending Medical Approval",
        "Approved & Verified",
        "Processing",
        "Shipped",
        "Delivered",
    ]

    if request.method == "POST":
        order_id = request.form.get("order_id", type=int)
        status = request.form.get("status", "Pending Medical Approval")
        order = Order.query.get_or_404(order_id)

        if status not in status_flow:
            flash("Invalid order status.", "error")
            return redirect(url_for("admin_orders"))

        current_rank = status_flow.index(order.status) if order.status in status_flow else -1
        next_rank = status_flow.index(status)

        if current_rank >= 0 and next_rank < current_rank:
            flash("Shipped and later order statuses cannot be moved backwards.", "error")
            return redirect(url_for("admin_orders"))

        previous_status = order.status
        approving_order = status == "Approved & Verified" and previous_status != "Approved & Verified"

        if approving_order and not order.stock_deducted:
            try:
                deduct_order_stock(order)
            except ValueError as error:
                db.session.rollback()
                flash(str(error), "error")
                return redirect(url_for("admin_orders"))

        order.status = status
        db.session.commit()
        if approving_order:
            flash("Order approved and stock deducted.", "success")
        else:
            flash("Order status updated.", "success")
        return redirect(url_for("admin_orders"))

    orders_list = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin/orders.html", orders=orders_list)


@app.route("/admin/users")
@admin_required
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users)


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", message="Page not found."), 404


@app.errorhandler(500)
def internal_error(_error):
    return render_template("error.html", message="Something went wrong."), 500


with app.app_context():
    db.create_all()

    with db.engine.connect() as connection:
        columns = {row[1] for row in connection.execute(text("PRAGMA table_info(orders)"))}
        if "stock_deducted" not in columns:
            connection.execute(text("ALTER TABLE orders ADD COLUMN stock_deducted BOOLEAN NOT NULL DEFAULT 0"))
            connection.execute(text("UPDATE orders SET stock_deducted = 1"))
            connection.commit()


if __name__ == "__main__":
    app.run(debug=True)
