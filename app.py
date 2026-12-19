"""SahteSite intentionally vulnerable local training app. DO NOT DEPLOY."""
from pathlib import Path
import sqlite3
from flask import Flask, abort, g, redirect, render_template, request, session, url_for, flash

ROOT = Path(__file__).resolve().parent
DB_DIR = ROOT / "instance"
DB_PATH = DB_DIR / "shop.db"
app = Flask(__name__)
# INTENTIONAL LAB FLAW: predictable secret; do not reuse outside this disposable lab.
app.secret_key = "sahte-site-dev-secret-change-me"
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
# Localhost only is enforced in the run block at the bottom.

def db():
    if "db" not in g:
        DB_DIR.mkdir(exist_ok=True)
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def seed():
    with app.app_context():
        con = db()
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, role TEXT DEFAULT 'customer', display_name TEXT);
        CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, name TEXT, category TEXT, price INTEGER, description TEXT, stock INTEGER);
        CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, product_id INTEGER, username TEXT, body TEXT);
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, item TEXT, total INTEGER, status TEXT);
        """)
        if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            con.executemany("INSERT INTO users(username,password,role,display_name) VALUES(?,?,?,?)", [
                ("admin","admin123","admin","Mağaza Yöneticisi"),
                ("ayse","123456","customer","Ayşe Demo"),
                ("mehmet","password","customer","Mehmet Demo")])
        if con.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            con.executemany("INSERT INTO products(name,category,price,description,stock) VALUES(?,?,?,?,?)", [
                ("Orbit Wireless","Teknoloji",2890,"Kablosuz kulaklık konsepti",12),
                ("Studio Desk Lamp","Yaşam",1740,"Minimal masa lambası",8),
                ("Mono Everyday Pack","Aksesuar",1250,"Günlük şehir çantası",21),
                ("Arc Portable Speaker","Teknoloji",3190,"Taşınabilir hoparlör",5),
                ("Forma Ceramic Set","Yaşam",980,"Seramik fincan seti",14)])
        if con.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
            con.executemany("INSERT INTO orders(user_id,item,total,status) VALUES(?,?,?,?)", [
                (2,"Orbit Wireless",2890,"Hazırlanıyor"),(3,"Forma Ceramic Set",980,"Kargoya verildi")])
        con.commit()

def current_user():
    if "uid" not in session:
        return None
    return db().execute("SELECT id,username,role,display_name FROM users WHERE id=?", (session["uid"],)).fetchone()

def admin_required():
    user = current_user()
    if not user or user["role"] != "admin":
        abort(403)
    return user

@app.before_request
def local_demo_guard():
    # Additional guard: reject requests whose Host header is not loopback.
    host = request.host.split(":")[0].strip("[]").lower()
    if host not in ("127.0.0.1", "localhost"):
        abort(403, "This training lab only runs on loopback.")

@app.route("/")
def index():
    products = db().execute("SELECT * FROM products ORDER BY id").fetchall()
    return render_template("index.html", products=products, user=current_user())

@app.route("/search")
def search():
    term = request.args.get("q", "")
    # INTENTIONAL LAB FLAW: unsafe SQL concatenation. Use only this local seeded DB.
    rows = db().execute("SELECT * FROM products WHERE name LIKE '%" + term + "%' OR category LIKE '%" + term + "%'").fetchall()
    # INTENTIONAL LAB FLAW: query is rendered as raw HTML by the template.
    return render_template("search.html", rows=rows, term=term, user=current_user())

@app.route("/product/<int:product_id>", methods=["GET", "POST"])
def product(product_id):
    item = db().execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if not item:
        abort(404)
    if request.method == "POST":
        body = request.form.get("body", "")
        username = current_user()["username"] if current_user() else "guest"
        # Data is parameterized in SQL; the intentional stored-XSS flaw is in template output.
        db().execute("INSERT INTO reviews(product_id,username,body) VALUES(?,?,?)", (product_id, username, body))
        db().commit()
        flash("Demo yorum eklendi.")
        return redirect(url_for("product", product_id=product_id))
    reviews = db().execute("SELECT * FROM reviews WHERE product_id=? ORDER BY id DESC", (product_id,)).fetchall()
    return render_template("product.html", item=item, reviews=reviews, user=current_user())

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username=request.form.get("username","").strip()[:32]
        password=request.form.get("password","")[:80]
        if not username or not password:
            flash("Kullanıcı adı ve parola gerekli.")
        else:
            try:
                cur=db().execute("INSERT INTO users(username,password,display_name) VALUES(?,?,?)",(username,password,username))
                db().commit()
                session["uid"]=cur.lastrowid
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                flash("Bu kullanıcı adı kullanılıyor.")
    return render_template("auth.html", mode="register", user=current_user())

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username=request.form.get("username","")
        password=request.form.get("password","")
        # INTENTIONAL LAB FLAW: plaintext password storage and weak demo passwords.
        row=db().execute("SELECT * FROM users WHERE username=? AND password=?",(username,password)).fetchone()
        if row:
            session["uid"]=row["id"]
            return redirect(url_for("index"))
        flash("Giriş bilgileri hatalı.")
    return render_template("auth.html", mode="login", user=current_user())

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/profile", methods=["GET","POST"])
def profile():
    user=current_user()
    if not user:
        return redirect(url_for("login"))
    if request.method=="POST":
        display_name=request.form.get("display_name", user["display_name"])
        # INTENTIONAL LAB FLAW: mass assignment — role is accepted from the client.
        role=request.form.get("role", user["role"])
        db().execute("UPDATE users SET display_name=?, role=? WHERE id=?",(display_name,role,user["id"]))
        db().commit()
        flash("Profil güncellendi.")
        return redirect(url_for("profile"))
    return render_template("profile.html", user=user)

@app.route("/orders/<int:order_id>")
def order_detail(order_id):
    user=current_user()
    if not user:
        return redirect(url_for("login"))
    # INTENTIONAL LAB FLAW: no owner check; any logged-in user can view any order ID.
    order=db().execute("SELECT * FROM orders WHERE id=?",(order_id,)).fetchone()
    if not order:
        abort(404)
    return render_template("order.html", order=order, user=user)

@app.route("/admin")
def admin():
    user=admin_required()
    users=db().execute("SELECT id,username,role FROM users ORDER BY id").fetchall()
    orders=db().execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    return render_template("admin.html", users=users, orders=orders, user=user)

@app.route("/checkout", methods=["GET","POST"])
def checkout():
    user=current_user()
    if not user:
        return redirect(url_for("login"))
    if request.method=="POST":
        # No payment, address or personal data is collected; this only creates a fictional order.
        item=request.form.get("item","Demo ürün")[:80]
        try: total=max(0,min(100000,int(request.form.get("total","0"))))
        except ValueError: total=0
        db().execute("INSERT INTO orders(user_id,item,total,status) VALUES(?,?,?,'Demo sipariş')",(user["id"],item,total))
        db().commit()
        flash("Demo sipariş oluşturuldu. Ödeme alınmadı.")
        return redirect(url_for("index"))
    return render_template("checkout.html", user=user)

@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", code=403, message="Bu alana erişim iznin yok."),403
@app.errorhandler(404)
def missing(_e):
    return render_template("error.html", code=404, message="Aradığın sayfa bulunamadı."),404

if __name__ == "__main__":
    seed()
    app.run(host="127.0.0.1", port=5000, debug=False)
