from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB = "construction.db"

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'customer'
    );
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, category TEXT NOT NULL, brand TEXT NOT NULL,
        supplier TEXT NOT NULL, price REAL NOT NULL, unit TEXT NOT NULL,
        description TEXT
    );
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL, total REAL NOT NULL,
        address TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Booked',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    count = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        sample = [
          ("Cement","Cement","UltraTech","BuildMart",380,"50 kg bag","High-strength OPC cement"),
          ("Cement","Cement","ACC","Sri Sai Traders",390,"50 kg bag","Quality cement for construction"),
          ("Cement","Cement","Ambuja","Metro Materials",375,"50 kg bag","Reliable cement for building work"),
          ("Steel Rods","Steel","Tata Tiscon","BuildMart",68,"kg","TMT reinforcement steel"),
          ("Steel Rods","Steel","JSW Neosteel","Sri Sai Traders",65,"kg","Strong TMT steel rods"),
          ("Bricks","Bricks","Red Clay","Metro Materials",9,"piece","Standard red clay bricks"),
          ("Bricks","Bricks","Fly Ash","BuildMart",7,"piece","Eco-friendly fly ash bricks"),
          ("M-Sand","Sand","Local Supplier","Sri Sai Traders",55,"cubic ft","Manufactured sand for construction"),
          ("River Sand","Sand","Local Supplier","Metro Materials",75,"cubic ft","Washed river sand")
        ]
        con.executemany("INSERT INTO products(name,category,brand,supplier,price,unit,description) VALUES(?,?,?,?,?,?,?)", sample)
    # Demo admin account
    admin = con.execute("SELECT id FROM users WHERE email=?", ("admin@example.com",)).fetchone()
    if not admin:
        con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                    ("Administrator","admin@example.com",generate_password_hash("admin123"),"admin"))
    con.commit()
    con.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access required.")
            return redirect(url_for("index"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    con = db()
    products = con.execute("SELECT * FROM products ORDER BY category, price").fetchall()
    con.close()
    return render_template("index.html", products=products)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name, email = request.form["name"].strip(), request.form["email"].strip().lower()
        password = request.form["password"]
        con = db()
        try:
            con.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                        (name,email,generate_password_hash(password)))
            con.commit()
            flash("Account created. Please log in.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That email is already registered.")
        finally:
            con.close()
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        con = db()
        user = con.execute("SELECT * FROM users WHERE email=?", (request.form["email"].lower(),)).fetchone()
        con.close()
        if user and check_password_hash(user["password"], request.form["password"]):
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            return redirect(url_for("admin") if user["role"] == "admin" else url_for("index"))
        flash("Invalid email or password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/compare")
def compare():
    category = request.args.get("category","")
    search = request.args.get("search","").strip()
    con = db()
    sql, params = "SELECT * FROM products WHERE 1=1", []
    if category:
        sql += " AND category=?"; params.append(category)
    if search:
        sql += " AND (name LIKE ? OR brand LIKE ? OR supplier LIKE ?)"
        params.extend([f"%{search}%"]*3)
    sql += " ORDER BY category, price"
    products = con.execute(sql, params).fetchall()
    categories = con.execute("SELECT DISTINCT category FROM products ORDER BY category").fetchall()
    con.close()
    return render_template("compare.html", products=products, categories=categories,
                           selected=category, search=search)

@app.route("/book/<int:product_id>", methods=["GET","POST"])
@login_required
def book(product_id):
    con = db()
    product = con.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if not product:
        con.close(); flash("Material not found."); return redirect(url_for("index"))
    if request.method == "POST":
        quantity = max(1, int(request.form.get("quantity",1)))
        address = request.form["address"].strip()
        if not address:
            flash("Please enter a delivery address.")
        else:
            total = quantity * product["price"]
            con.execute("INSERT INTO orders(user_id,product_id,quantity,total,address) VALUES(?,?,?,?,?)",
                        (session["user_id"],product_id,quantity,total,address))
            con.commit(); con.close()
            flash("Your booking has been placed successfully.")
            return redirect(url_for("my_orders"))
    con.close()
    return render_template("book.html", product=product)

@app.route("/orders")
@login_required
def my_orders():
    con = db()
    orders = con.execute("""SELECT orders.*, products.name, products.brand, products.unit, products.supplier
                            FROM orders JOIN products ON orders.product_id=products.id
                            WHERE orders.user_id=? ORDER BY orders.id DESC""",
                         (session["user_id"],)).fetchall()
    con.close()
    return render_template("orders.html", orders=orders)

@app.route("/admin")
@admin_required
def admin():
    con = db()
    products = con.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    orders = con.execute("""SELECT orders.*, users.name AS customer, products.name AS material
                            FROM orders JOIN users ON orders.user_id=users.id
                            JOIN products ON orders.product_id=products.id ORDER BY orders.id DESC""").fetchall()
    con.close()
    return render_template("admin.html", products=products, orders=orders)

@app.route("/admin/product", methods=["POST"])
@admin_required
def add_product():
    fields = [request.form.get(k,"").strip() for k in
              ("name","category","brand","supplier","unit","description")]
    try:
        price = float(request.form["price"])
        if price <= 0: raise ValueError()
        con = db()
        con.execute("""INSERT INTO products(name,category,brand,supplier,price,unit,description)
                       VALUES(?,?,?,?,?,?,?)""",
                    (fields[0],fields[1],fields[2],fields[3],price,fields[4],fields[5]))
        con.commit(); con.close()
        flash("Material added.")
    except (ValueError, KeyError):
        flash("Enter a valid positive price.")
    return redirect(url_for("admin"))

@app.route("/admin/delete/<int:product_id>", methods=["POST"])
@admin_required
def delete_product(product_id):
    con = db()
    con.execute("DELETE FROM products WHERE id=?", (product_id,))
    con.commit(); con.close()
    flash("Material deleted.")
    return redirect(url_for("admin"))

@app.route("/admin/status/<int:order_id>", methods=["POST"])
@admin_required
def update_status(order_id):
    status = request.form.get("status")
    if status in ["Booked","Confirmed","Out for delivery","Delivered","Cancelled"]:
        con = db()
        con.execute("UPDATE orders SET status=? WHERE id=?", (status,order_id))
        con.commit(); con.close()
        flash("Order status updated.")
    return redirect(url_for("admin"))
init_db()

if __name__ == "__main__":
    app.run(debug=True)
