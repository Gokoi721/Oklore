from flask import *
from supabase import create_client, Client
from dotenv import load_dotenv
import os
import requests

load_dotenv()  # для завантаження .env

app = Flask(__name__)
app.secret_key = "secret123"
SUPABASE_URL = os.getenv("LINK_DB")
SUPABASE_KEY = os.getenv("API_KEY")

print("URL:", SUPABASE_URL)
print("KEY:", SUPABASE_KEY[:20])
ADMIN_CODE = os.getenv("ADMIN_CODE")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

BOT_TOKEN = "8892530756:AAE_lFbnSjga1BjPwbI-j_8pFJxVrZxYwCM"
CHAT_ID = "1483823799"

def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    
    r = requests.post(url, data={
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML"
    })

    print(r.text)

def read_users():
    result = supabase.table("users").select("*").execute()
    return result.data

def insert_data(username, password):
    result = supabase.table("users").insert({
        "user": username,
        "password": password
    }).execute()

    return result

# --- Шлях головної сторінки ---
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        user = request.form["username"]
        password = request.form["password"]
        getStatus = insert_data(user,password)
        session["user_id"] = getStatus.data[0]['id']
        return redirect("/catalog")
    data = read_users()
    return render_template("index.html", users=data)

@app.route("/catalog")
def catalog():

    if not session.get("user_id"):
        return redirect("/")


    products = supabase.table("products")\
        .select("*")\
        .execute()


    cart = supabase.table("cart")\
        .select("*")\
        .eq("user_id", session["user_id"])\
        .execute()


    cart_count = len(cart.data)


    return render_template(
        "catalog.html",
        products=products.data,
        cart_count=cart_count
    )

@app.route("/add-to-cart", methods=["POST"])
def add_to_cart():

    if not session.get("user_id"):
        return redirect("/")


    name = request.form["name"]
    price = int(request.form["price"])
    image = request.form["image"]
    category = request.form["category"]

    user_id = session.get("user_id")


    existing = supabase.table("cart")\
        .select("*")\
        .eq("user_id", user_id)\
        .eq("product_name", name)\
        .execute()



    if existing.data:

        quantity = existing.data[0]["quantity"]


        supabase.table("cart")\
            .update({
                "quantity": quantity + 1
            })\
            .eq("id", existing.data[0]["id"])\
            .execute()



    else:

        supabase.table("cart").insert({

            "user_id": user_id,

            "product_name": name,

            "price": price,

            "image": image,

            "quantity": 1

        }).execute()



    flash(f"✅ Додано в кошик: {name}", "success")


    return redirect("/catalog")


@app.route("/cart")
def cart():
    if not session.get("user_id"):
        return redirect("/")

    user_id = session.get("user_id")

    cart_items = supabase.table("cart")\
        .select("*")\
        .eq("user_id", user_id)\
        .execute()

    return render_template(
        "cart.html",
        items=cart_items.data
    )

@app.route("/remove-item/<int:item_id>")
def remove_item(item_id):

    supabase.table("cart")\
        .delete()\
        .eq("id", item_id)\
        .execute()

    return redirect("/cart")

@app.route("/plus/<int:item_id>")
def plus(item_id):

    item = supabase.table("cart")\
        .select("*")\
        .eq("id", item_id)\
        .execute()

    quantity = item.data[0]["quantity"]

    supabase.table("cart")\
        .update({
            "quantity": quantity + 1
        })\
        .eq("id", item_id)\
        .execute()

    return redirect("/cart")

@app.route("/minus/<int:item_id>")
def minus(item_id):

    item = supabase.table("cart")\
        .select("*")\
        .eq("id", item_id)\
        .execute()

    quantity = item.data[0]["quantity"]

    if quantity > 1:

        supabase.table("cart")\
            .update({
                "quantity": quantity - 1
            })\
            .eq("id", item_id)\
            .execute()

    return redirect("/cart")


@app.route("/checkout")
def checkout():

    if not session.get("user_id"):
        return redirect("/")


    user_id = session.get("user_id")


    cart_items = supabase.table("cart")\
        .select("*")\
        .eq("user_id", user_id)\
        .execute()


    if not cart_items.data:
        return redirect("/cart")


    total = 0

    text = "🛒 НОВЕ ЗАМОВЛЕННЯ\n\n"


    for item in cart_items.data:

        name = item["product_name"]
        price = int(item["price"])
        qty = item["quantity"]

        total += price * qty


        text += f"• {name} x{qty} = {price * qty} грн\n"


    text += f"\n💰 Всього: {total} грн"


    send_telegram_message(text)

    supabase.table("orders").insert({

    "user_id": user_id,

    "products": text,

    "total": total,

    "status": "🟡 Нове"

}).execute()


    supabase.table("cart")\
        .delete()\
        .eq("user_id", user_id)\
        .execute()


    flash("✅ Замовлення оформлено!", "success")


    return redirect("/catalog")


@app.route("/register", methods=["POST"])
def register():
    user = request.form["username"]
    password = request.form["password"]

    supabase.table("users").insert({
        "user": user,
        "password": password
    }).execute()

    return redirect("/")



@app.route("/admin-login", methods=["POST"])
def admin_login():

    code = request.form["code"]

    if code == ADMIN_CODE:
        session["is_admin"] = True
        return redirect("/admin")

    flash("Невірний код!", "error")
    return redirect("/catalog")


@app.route("/admin")
def admin():

    if not session.get("is_admin"):
        return "Доступ заборонено!", 403

    return render_template("admin.html")



@app.route("/admin-logout")
def admin_logout():

    session.pop("is_admin", None)

    return redirect("/catalog")


    return redirect("/admin")


@app.route("/api/products")
def api_products():
    products = supabase.table("products").select("*").execute().data
    return jsonify(products)


@app.route("/delete-product/<int:product_id>", methods=["POST"])
def delete_product(product_id):

    if not session.get("is_admin"):
        return "Forbidden", 403

    supabase.table("products")\
        .delete()\
        .eq("id", product_id)\
        .execute()

    return jsonify({"ok": True})


@app.route("/update-product/<int:product_id>", methods=["POST"])
def update_product(product_id):

    if not session.get("is_admin"):
        return "Forbidden", 403

    data = request.json

    supabase.table("products")\
        .update({
    "name": data["name"],
    "price": data["price"],
    "image": data["image"],
    "category": data["category"]
})\
        .eq("id", product_id)\
        .execute()

    return jsonify({"ok": True})

@app.route("/profile")
def profile():

    if not session.get("user_id"):
        return redirect("/")


    user_id = session.get("user_id")


    user = supabase.table("users")\
        .select("*")\
        .eq("id", user_id)\
        .execute()


    orders = supabase.table("orders")\
        .select("*")\
        .eq("user_id", user_id)\
        .execute()


    return render_template(
        "profile.html",
        user=user.data[0],
        orders=orders.data
    )

@app.route("/add-product", methods=["POST"])
def add_product():

    if not session.get("is_admin"):
        return "Forbidden", 403

    name = request.form["name"]
    price = int(request.form["price"])
    image = request.form["image"]
    category = request.form["category"] 

    supabase.table("products").insert({
        "name": name,
        "price": price,
        "image": image,
        "category": category
    }).execute()

    return redirect("/admin")







app.run(debug=True, host="0.0.0.0", use_reloader=False, port=int(os.environ.get("PORT", 5000)))
