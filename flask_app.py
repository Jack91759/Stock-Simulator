from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import yfinance as yf
import time

from models import db, User, Transaction

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///stocks.db'

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- PRICE CACHE ----------------
price_cache = {}
CACHE_TTL = 60  # seconds

def get_price(symbol):
    now = time.time()
    symbol = symbol.upper()

    print(f'{now}: {symbol}')

    # Return cached price if valid
    if symbol in price_cache:
        price, timestamp = price_cache[symbol]
        if now - timestamp < CACHE_TTL:
            return price

    try:
        stock = yf.Ticker(symbol)

        # Use fast_info first (more reliable than history("1d"))
        price = stock.fast_info.get("last_price")

        print(f'{now}: {symbol} - {price}')

        # Fallback if fast_info fails
        if not price:
            hist = stock.history(period="5d")
            if hist.empty:
                return None
            price = hist["Close"].dropna().iloc[-1]

        price = float(price)
        price_cache[symbol] = (price, now)
        return price

    except Exception as e:
        print(f"Error fetching price for {symbol}: {e}")
        return None

# ---------------- HOLDINGS AGGREGATION ----------------
def get_holdings(user):
    transactions = Transaction.query.filter_by(user_id=user.id).all()
    holdings = {}

    for tx in transactions:
        holdings.setdefault(tx.symbol, 0)
        holdings[tx.symbol] += tx.shares

    # remove zero positions
    holdings = {k:v for k,v in holdings.items() if v > 0}
    return holdings

def calculate_portfolio(user):
    holdings = get_holdings(user)
    total = user.cash
    yesterday_total = user.cash

    for symbol, shares in holdings.items():
        try:
            stock = yf.Ticker(symbol)
            hist = stock.history(period="5d")

            if hist.empty or len(hist) < 2:
                continue

            closes = hist["Close"].dropna()

            if len(closes) < 2:
                continue

            today = closes.iloc[-1]
            yesterday = closes.iloc[-2]

            total += today * shares
            yesterday_total += yesterday * shares

        except Exception as e:
            print(f"Portfolio calc error for {symbol}: {e}")
            continue

    daily_return = (
        ((total - yesterday_total) / yesterday_total) * 100
        if yesterday_total else 0
    )

    return round(total, 2), round(daily_return, 2)

# ---------------- ROUTES ----------------

@app.route("/")
def home():
    return redirect(url_for("dashboard"))

@app.route("/send", methods=["GET", "POST"])
@login_required
def send_money():
    if request.method == "POST":
        username = request.form["username"]
        amount = float(request.form["amount"])

        #if amount <= 0:
        #    flash("Invalid amount")
        #    return redirect(url_for("send_money"))

        if current_user.cash < amount:
            flash("Not enough cash")
            return redirect(url_for("send_money"))

        recipient = User.query.filter_by(username=username).first()

        if not recipient:
            flash("User not found")
            return redirect(url_for("send_money"))

        if recipient.id == current_user.id:
            flash("You can't send money to yourself")
            return redirect(url_for("send_money"))

        current_user.cash -= amount
        recipient.cash += amount

        db.session.commit()

        flash(f"Sent ${amount} to {recipient.username}")
        return redirect(url_for("dashboard"))

    return render_template("send.html")

# REGISTER
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        if User.query.filter_by(username=username).first():
            flash("Username exists")
            return redirect(url_for("register"))

        db.session.add(User(username=username, password=password))
        db.session.commit()
        return redirect(url_for("login"))

    return render_template("register.html")

# LOGIN
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"]).first()
        if user and check_password_hash(user.password, request.form["password"]):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Invalid credentials")

    return render_template("login.html")

# LOGOUT
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/api/live")
@login_required
def live_prices():
    holdings = get_holdings(current_user)
    data = {}

    for symbol, shares in holdings.items():
        price = get_price(symbol)
        data[symbol] = {
            "price": round(price, 2),
            "value": round(price * shares, 2)
        }

    total, daily = calculate_portfolio(current_user)

    return jsonify({
        "holdings": data,
        "total": total,
        "daily": daily,
        "cash": round(current_user.cash, 2)
    })

def admin_required():
    if not current_user.is_admin:
        flash("Admin access required")
        return redirect(url_for("dashboard"))

@app.route("/admin")
@login_required
def admin_panel():
    if not current_user.is_admin:
        current_user.is_admin = 1

    users = User.query.all()
    return render_template("admin.html", users=users)

@app.route("/admin/reset/<int:user_id>")
@login_required
def reset_user(user_id):
    if not current_user.is_admin:
        return redirect(url_for("dashboard"))

    user = User.query.get(user_id)
    user.cash = 100000.0
    Transaction.query.filter_by(user_id=user.id).delete()
    db.session.commit()
    flash("User reset")
    return redirect(url_for("admin_panel"))

def get_prices(symbol):
    try:
        stock = yf.Ticker(symbol)
        hist = stock.history(period="1d")

        if hist.empty:
            return None

        return float(hist["Close"].iloc[-1])
    except Exception:
        return None

@app.route("/stock")
@login_required
def stock_redirect():
    symbol = request.args.get("symbol")

    if not symbol:
        flash("Enter a stock symbol.")
        return redirect(url_for("dashboard"))

    return redirect(url_for("stock_page", symbol=symbol.upper()))

@app.route("/stock/<symbol>")
@login_required
def stock_page(symbol):
    symbol = symbol.upper()

    print(symbol)

    price = get_price(symbol)

    if price is None:
        flash("Invalid or unavailable stock symbol.")
        return redirect(url_for("dashboard"))

    holdings = get_holdings(current_user)
    shares_owned = holdings.get(symbol, 0)

    return render_template(
        "stock.html",
        symbol=symbol,
        price=round(price, 2),
        shares_owned=shares_owned
    )

@app.route("/api/chart/<symbol>/<range>")
@login_required
def chart_data(symbol, range):
    stock = yf.Ticker(symbol)

    period_map = {
        "1d": "1d",
        "1w": "5d",
        "1m": "1mo",
        "3m": "3mo",
        "1y": "1y"
    }

    period = period_map.get(range, "1mo")
    hist = stock.history(period=period, interval="1d")

    return jsonify({
        "labels": hist.index.strftime("%Y-%m-%d").tolist(),
        "prices": hist["Close"].tolist()
    })

# DASHBOARD
@app.route("/dashboard", methods=["GET","POST"])
@login_required
def dashboard():

    if request.method == "POST":
        symbol = request.form["symbol"].upper()
        shares = float(request.form["shares"])
        action = request.form["action"]

        price = get_price(symbol)

        if action == "buy":
            cost = price * shares
            if current_user.cash >= cost:
                current_user.cash -= cost
                db.session.add(Transaction(
                    user_id=current_user.id,
                    symbol=symbol,
                    shares=shares,
                    price=price
                ))
        elif action == "sell":
            holdings = get_holdings(current_user)
            if symbol in holdings and holdings[symbol] >= shares:
                current_user.cash += price * shares
                db.session.add(Transaction(
                    user_id=current_user.id,
                    symbol=symbol,
                    shares=-shares,
                    price=price
                ))
            else:
                flash("Not enough shares")

        db.session.commit()

    holdings = get_holdings(current_user)
    portfolio_total, daily_return = calculate_portfolio(current_user)

    enriched = []
    for symbol, shares in holdings.items():
        price = get_price(symbol)
        enriched.append({
            "symbol": symbol,
            "shares": shares,
            "price": round(price,2),
            "value": round(price*shares,2)
        })

    transactions = Transaction.query.filter_by(user_id=current_user.id)\
                    .order_by(Transaction.timestamp.desc()).limit(50)

    return render_template("dashboard.html",
                           holdings=enriched,
                           cash=round(current_user.cash,2),
                           total=portfolio_total,
                           daily_return=daily_return,
                           transactions=transactions)

# CHART DATA
@app.route("/chart/<symbol>")
@login_required
def chart(symbol):
    stock = yf.Ticker(symbol)
    hist = stock.history(period="1mo")

    data = {
        "labels": hist.index.strftime("%Y-%m-%d").tolist(),
        "prices": hist["Close"].tolist()
    }
    return jsonify(data)

# LEADERBOARD
@app.route("/leaderboard")
@login_required
def leaderboard():
    users = User.query.all()
    ranking = []

    for user in users:
        total, _ = calculate_portfolio(user)

        # hide default accounts
        if total == 100000:
            continue

        ranking.append((user.username, total))

    ranking.sort(key=lambda x: x[1], reverse=True)

    return render_template("leaderboard.html", rankings=ranking)

# Admin Panel to show database content
@app.route("/admin/users")
@login_required
def view_users():
    if not current_user.is_admin:
        flash("Admin access required")
        return redirect(url_for("dashboard"))

    users = User.query.all()  # Fetch all users from the database
    return render_template("admin_users.html", users=users)

# Admin route to modify user (for example, change cash balance)
@app.route("/admin/edit_user/<int:user_id>", methods=["GET", "POST"])
@login_required
def edit_user(user_id):
    if not current_user.is_admin:
        flash("Admin access required")
        return redirect(url_for("dashboard"))

    user = User.query.get(user_id)  # Fetch the user to edit

    if not user:
        flash("User not found")
        return redirect(url_for("view_users"))

    if request.method == "POST":
        # Modify user properties
        user.username = request.form["username"]
        user.cash = float(request.form["cash"])  # Example: modify cash balance
        db.session.commit()
        flash("User updated successfully")
        return redirect(url_for("view_users"))

    return render_template("edit_user.html", user=user)

# Admin route to delete user
@app.route("/admin/delete_user/<int:user_id>")
@login_required
def delete_user(user_id):
    if not current_user.is_admin:
        flash("Admin access required")
        return redirect(url_for("dashboard"))

    user = User.query.get(user_id)
    if user:
        db.session.delete(user)
        db.session.commit()
        flash("User deleted successfully")
    else:
        flash("User not found")

    return redirect(url_for("view_users"))

if __name__ == "__main__":
    app.run(debug=True)