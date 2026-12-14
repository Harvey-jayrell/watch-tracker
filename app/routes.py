import hmac
import secrets
from datetime import date
from functools import wraps

from flask import (Blueprint, abort, current_app, jsonify, redirect,
                   render_template, request, session, url_for)
from sqlalchemy import text

from . import db
from .models import Watch, split_profit

bp = Blueprint("main", __name__)


@bp.before_request
def csrf_protect():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    if request.method == "POST":
        sent = request.form.get("csrf", "")
        if not hmac.compare_digest(sent, session["csrf"]):
            abort(400, "Bad CSRF token")


@bp.app_context_processor
def inject_csrf():
    return {"csrf": session.get("csrf", "")}


def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("auth"):
            return redirect(url_for("main.login"))
        return f(*a, **kw)
    return wrapper


def to_int(name, default=0):
    raw = (request.form.get(name) or "").strip()
    if raw == "":
        return default
    value = int(raw)
    if value < 0:
        raise ValueError(f"{name} cannot be negative")
    return value


def to_date(name, default=None):
    raw = (request.form.get(name) or "").strip()
    return date.fromisoformat(raw) if raw else default


@bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify(status="ok")
    except Exception:
        return jsonify(status="db_error"), 503


@bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        pw = request.form.get("password", "")
        if hmac.compare_digest(pw, current_app.config["ADMIN_PASSWORD"]):
            session.clear()
            session["auth"] = True
            session["csrf"] = secrets.token_hex(16)
            return redirect(url_for("main.index"))
        error = "Wrong password"
    return render_template("login.html", error=error)


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.login"))


@bp.get("/")
@login_required
def index():
    cfg = current_app.config
    watches = Watch.query.order_by(Watch.bought_on.desc()).all()
    stock = [w for w in watches if not w.sold]
    sold = [w for w in watches if w.sold]

    totals = {"business": 0, "personal": 0, "reserve": 0}
    for w in sold:
        s = split_profit(w.profit, cfg["SPLIT_BUSINESS"], cfg["SPLIT_PERSONAL"])
        for k in totals:
            totals[k] += s[k]

    return render_template(
        "index.html", stock=stock, sold=sold, totals=totals,
        tied=sum(w.landed_cost for w in stock),
        total_profit=sum(w.profit for w in sold),
        stale=cfg["STALE_DAYS"],
        split=split_profit,
        cfg=cfg,
    )


@bp.route("/watch/new", methods=["GET", "POST"])
@bp.route("/watch/<int:wid>", methods=["GET", "POST"])
@login_required
def edit(wid=None):
    watch = db.get_or_404(Watch, wid) if wid else Watch()
    error = None
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            if not name:
                raise ValueError("Name is required")
            watch.name = name
            watch.reference = request.form.get("reference", "").strip()
            watch.buy_price = to_int("buy_price")
            watch.buy_shipping = to_int("buy_shipping")
            watch.repair_cost = to_int("repair_cost")
            watch.bought_on = to_date("bought_on", date.today())
            watch.sell_price = to_int("sell_price", None)
            watch.sell_shipping = to_int("sell_shipping")
            watch.sold_on = to_date("sold_on", date.today() if watch.sell_price is not None else None)
            watch.notes = request.form.get("notes", "").strip()
            if watch.buy_price <= 0:
                raise ValueError("Buy price must be above 0")
            db.session.add(watch)
            db.session.commit()
            return redirect(url_for("main.index"))
        except ValueError as e:
            db.session.rollback()
            error = str(e)
    return render_template("form.html", w=watch, error=error)


@bp.post("/watch/<int:wid>/delete")
@login_required
def delete(wid):
    db.session.delete(db.get_or_404(Watch, wid))
    db.session.commit()
    return redirect(url_for("main.index"))
