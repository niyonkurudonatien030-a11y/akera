"""The market: food products, animals and farm materials for sale, and buy requests; others filter and book."""
import json
import secrets
from pathlib import Path

from flask import Blueprint, current_app, g, jsonify, request, send_file

from .. import audit
from ..common import ApiError, TRADER_ROLES, field, iso, json_body, new_public_id, parse_iso
from ..database import get_db
from ..security import login_required
from ..services import blocks, itemalerts, readiness, reliability
from ..services import catalog as K
from ..services import transactions as T
from ..services.matching import haversine_km

bp = Blueprint("listings", __name__, url_prefix="/api")
MAX_PHOTOS = 4


def photos_of(db, listing_id):
    return [r[0] for r in db.execute("SELECT public_id FROM listing_photos WHERE listing_id=? ORDER BY id", (listing_id,))]


def listing_json(db, r, viewer, distance=None):
    o = db.execute("SELECT public_id, full_name, business_name, role, district, is_verified FROM users WHERE id=?", (r["owner_id"],)).fetchone()
    spec = K.ITEMS[r["item"]]
    return {"id": r["public_id"], "listing_type": r["listing_type"], "category": r["category"], "item": r["item"], "item_label": spec["label"],
            "kind": r["kind"], "title": r["title"], "unit": r["unit"], "details": json.loads(r["details_json"]), "photos": photos_of(db, r["id"]), "qty_total": r["qty_total"],
            "qty_left": r["qty_left"], "unit_price": r["unit_price"],
            "location_name": r["location_name"], "district": r["district"], "latitude": r["latitude"], "longitude": r["longitude"],
            "available_from": r["available_from"], "available_until": r["available_until"],
            "quality_requirements": {"min_lactometer": r["min_lactometer"], "max_lactometer": r["max_lactometer"],
                                     "max_temperature_c": r["max_temperature_c"],
                                     "max_transit_minutes": r["max_transit_minutes"]},
            "terms": r["terms"], "status": r["status"], "created_at": r["created_at"], "mine": r["owner_id"] == viewer["id"],
            "distance_km": round(distance, 1) if distance is not None else None,
            "saved": db.execute("SELECT 1 FROM saved_listings WHERE user_id=? AND listing_id=?", (viewer["id"], r["id"])).fetchone() is not None,
            "owner": {"id": o["public_id"], "name": o["business_name"] or o["full_name"], "role": o["role"],
                      "district": o["district"], "is_verified": bool(o["is_verified"])},
            "licence": spec.get("licence") if r["listing_type"] == "SELL" else None,
            "can_book": r["status"] == "OPEN" and r["owner_id"] != viewer["id"] and viewer["role"] in TRADER_ROLES}


@bp.get("/public/catalog")
def catalog():
    """Categories, products, units and label details. The website builds its forms from this list."""
    r = jsonify(K.public())
    r.headers["Cache-Control"] = "public, max-age=300"
    return r


@bp.post("/listings")
@login_required(*TRADER_ROLES)
def create_listing():
    db, d, u = get_db(), json_body(), g.user
    ltype = field(d, "listing_type", choices=("SELL", "BUY"))
    item = field(d, "item", choices=tuple(K.ITEMS))
    spec, selling = K.ITEMS[item], ltype == "SELL"
    readiness.require_ready(db, u)          # payment method + identity/legal document first
    if selling and spec.get("licence"):
        readiness.require_licence(db, u, spec["licence"], f"Selling {spec['label'].lower()}")
    unit = field(d, "unit", required=False, default=spec["units"][0], choices=spec["units"])
    kind = field(d, "kind", required=selling and bool(spec.get("types")), choices=spec.get("types") or (None,)) if d.get("kind") or spec.get("types") else None
    title = field(d, "title", required=False, default=kind or spec["label"], maxlen=80)
    details = K.read_details(item, d.get("details"), selling)
    quantity = K.check_quantity(field(d, "quantity", "float", min=0.5, max=1000000), unit)
    price = field(d, "unit_price", "int", min=1, max=1000000000)
    milk = item == "milk"
    lo = field(d, "min_lactometer", "float", required=False, min=1.0, max=1.1) if milk else None
    hi = field(d, "max_lactometer", "float", required=False, min=1.0, max=1.1) if milk else None
    if lo is not None and hi is not None and lo > hi:
        raise ApiError("Minimum lactometer reading cannot be above the maximum", 422)
    lat = field(d, "latitude", "float", required=False, min=-90, max=90)
    lon = field(d, "longitude", "float", required=False, min=-180, max=180)
    if (lat is None) != (lon is None):
        raise ApiError("Give both latitude and longitude, or neither", 422)
    avail_from = field(d, "available_from", "datetime", required=False, default=iso())
    until_raw = field(d, "available_until", required=False)
    until = None
    if until_raw:
        until = iso(parse_iso(until_raw + "T23:59:59Z" if len(until_raw) == 10 else until_raw))
        if until < avail_from:
            raise ApiError("'available_until' must be after 'available_from'", 422)
    pid = new_public_id("L")
    cols = {"public_id": pid, "listing_type": ltype, "owner_id": u["id"], "category": spec["category"], "item": item, "kind": kind, "title": title,
            "unit": unit, "details_json": json.dumps(details, ensure_ascii=False), "qty_total": quantity, "qty_left": quantity, "unit_price": price,
            "location_name": field(d, "location_name", maxlen=120), "district": field(d, "district", required=False, default=u["district"], maxlen=60),
            "latitude": lat, "longitude": lon, "available_from": avail_from, "available_until": until, "min_lactometer": lo, "max_lactometer": hi,
            "max_temperature_c": field(d, "max_temperature_c", "float", required=False, min=-30, max=60) if spec["category"] == "food" else None,
            "max_transit_minutes": field(d, "max_transit_minutes", "int", required=False, min=10, max=1440),
            "terms": field(d, "terms", required=False, maxlen=1000), "created_at": iso()}
    cur = db.execute(f"INSERT INTO listings ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", tuple(cols.values()))
    audit.log(db, "LISTING_CREATED", u["id"], None, {"listing": pid, "type": ltype, "item": item, "quantity": quantity})
    r = db.execute("SELECT * FROM listings WHERE id=?", (cur.lastrowid,)).fetchone()
    from .community import notify_followers
    told = notify_followers(db, u, r)
    itemalerts.tell(db, u, r, skip=told)
    return jsonify(listing_json(db, r, u)), 201


# ---------------- photos of the goods ----------------
def _own_listing(db, pid):
    r = db.execute("SELECT * FROM listings WHERE public_id=? AND owner_id=?", (pid, g.user["id"])).fetchone()
    if not r:
        raise ApiError("Listing not found", 404)
    return r


@bp.post("/listings/<pid>/photos")
@login_required(*TRADER_ROLES)
def add_photo(pid):
    """Up to four photos. Each is redrawn as a clean JPEG, so hidden location and camera details are removed."""
    db = get_db()
    r = _own_listing(db, pid)
    if r["status"] == "CANCELLED":
        raise ApiError("This listing is cancelled", 409)
    if db.execute("SELECT COUNT(*) FROM listing_photos WHERE listing_id=?", (r["id"],)).fetchone()[0] >= MAX_PHOTOS:
        raise ApiError(f"A listing can have up to {MAX_PHOTOS} photos", 409)
    f = request.files.get("photo")
    data = f.read() if f else b""
    if not data:
        raise ApiError("Add a photo", 422)
    from .posts import clean_photo
    name = f"item-{secrets.token_hex(12)}.jpg"
    (Path(current_app.config["POSTS_DIR"]) / name).write_bytes(clean_photo(data))
    ph = new_public_id("PH")
    db.execute("INSERT INTO listing_photos (public_id, listing_id, filename, created_at) VALUES (?,?,?,?)", (ph, r["id"], name, iso()))
    return jsonify({"id": ph}), 201


@bp.delete("/listings/<pid>/photos/<ph>")
@login_required()
def remove_photo(pid, ph):
    db = get_db()
    r = _own_listing(db, pid)
    p = db.execute("SELECT * FROM listing_photos WHERE public_id=? AND listing_id=?", (ph, r["id"])).fetchone()
    if not p:
        raise ApiError("Photo not found", 404)
    db.execute("DELETE FROM listing_photos WHERE id=?", (p["id"],))
    (Path(current_app.config["POSTS_DIR"]) / p["filename"]).unlink(missing_ok=True)
    return jsonify({"ok": True})


@bp.get("/listing-photos/<ph>")
def photo_file(ph):
    """Public, like the offer itself: photos of listings by active accounts that are not cancelled."""
    p = get_db().execute("SELECT p.filename FROM listing_photos p JOIN listings l ON l.id=p.listing_id JOIN users u ON u.id=l.owner_id "
                         "WHERE p.public_id=? AND l.status!='CANCELLED' AND u.account_status='active'", (ph,)).fetchone()
    path = Path(current_app.config["POSTS_DIR"]) / p["filename"] if p else None
    if not path or not path.exists():
        raise ApiError("Photo not found", 404)
    return send_file(path, mimetype="image/jpeg", max_age=86400)


@bp.get("/listings")
@login_required()
def search_listings():
    db, u, a = get_db(), g.user, request.args
    T.sweep_expired(db)
    q, args = "SELECT * FROM listings WHERE 1=1", []
    if a.get("mine") == "1":
        q += " AND owner_id=?"
        args.append(u["id"])
    else:
        q += " AND status='OPEN' AND owner_id!=? AND (available_until IS NULL OR available_until>=?)"
        args += [u["id"], iso()]
    if a.get("type") in ("SELL", "BUY"):
        q += " AND listing_type=?"
        args.append(a["type"])
    if a.get("category") in K.CATEGORIES:
        q += " AND category=?"
        args.append(a["category"])
    if a.get("item") in K.ITEMS:
        q += " AND item=?"
        args.append(a["item"])
    for key in ("use", "form", "condition"):
        if a.get(key) in [o[0] for o in K.FIELDS[key][2]["options"]]:
            q += f" AND json_extract(details_json, '$.{key}')=?"
            args.append(a[key])
    if a.get("standard") == "1":
        q += " AND json_extract(details_json, '$.standard_id') IS NOT NULL"
    if a.get("mine") != "1":            # goods past their expiry date are no longer offered
        q += " AND (listing_type='BUY' OR json_extract(details_json, '$.expiry_date') IS NULL OR json_extract(details_json, '$.expiry_date')>=?)"
        args.append(iso()[:10])
    words = (a.get("q") or "").strip()[:60]
    if words:
        like = "%" + words.replace("\\", "").replace("%", "").replace("_", "") + "%"
        names = [k for k, v in K.ITEMS.items() if words.lower() in v["label"].lower()]
        q += " AND (title LIKE ? OR kind LIKE ? OR details_json LIKE ? OR item IN (" + ",".join("?" * len(names)) + "))"
        args += [like, like, like, *names]
    num = lambda k: float(a[k]) if a.get(k) not in (None, "") else None
    try:
        min_l, max_p, min_p, near_lat, near_lon, max_km = (num(k) for k in
                                                            ("min_qty", "max_price", "min_price", "near_lat", "near_lng", "max_km"))
    except ValueError:
        raise ApiError("Filters must be numbers", 422)
    if min_l is not None:
        q += " AND qty_left>=?"
        args.append(min_l)
    if max_p is not None:
        q += " AND unit_price<=?"
        args.append(max_p)
    if min_p is not None:
        q += " AND unit_price>=?"
        args.append(min_p)
    if a.get("district"):
        q += " AND district=?"
        args.append(a["district"].strip())
    items, hidden = [], blocks.hidden_ids(db, u["id"])
    if a.get("saved") == "1":
        q += " AND id IN (SELECT listing_id FROM saved_listings WHERE user_id=?)"
        args.append(u["id"])
    for r in db.execute(q + " ORDER BY id DESC LIMIT 300", args):
        if r["owner_id"] in hidden:
            continue
        dist = None
        if near_lat is not None and near_lon is not None and r["latitude"] is not None:
            dist = haversine_km(near_lat, near_lon, r["latitude"], r["longitude"])
            if max_km is not None and dist > max_km:
                continue
        elif max_km is not None and near_lat is not None:
            continue
        items.append((r, dist))
    sort = a.get("sort", "newest")
    if sort == "price_asc":
        items.sort(key=lambda x: x[0]["unit_price"])
    elif sort == "price_desc":
        items.sort(key=lambda x: -x[0]["unit_price"])
    elif sort == "quantity":
        items.sort(key=lambda x: -x[0]["qty_left"])
    elif sort == "nearest":
        items.sort(key=lambda x: (x[1] is None, x[1] or 0))
    return jsonify([listing_json(db, r, u, dist) for r, dist in items])


@bp.get("/listings/<pid>")
@login_required()
def get_listing(pid):
    db = get_db()
    r = db.execute("SELECT * FROM listings WHERE public_id=?", (pid,)).fetchone()
    if not r or blocks.between(db, r["owner_id"], g.user["id"]):
        raise ApiError("Listing not found", 404)
    return jsonify({**listing_json(db, r, g.user), "reliability": reliability.of(db, r["owner_id"])})


# ---------------- for you, saved listings, alerts ----------------
@bp.get("/listings/for-you")
@login_required()
def for_you():
    """Up to three open listings that fit this person, each with the reasons."""
    db = get_db()
    return jsonify([{**listing_json(db, r, g.user), "why": why} for r, why in itemalerts.for_you(db, g.user)])


@bp.post("/listings/<pid>/save")
@login_required()
def save_listing(pid):
    """Save a listing, or remove it if it was saved."""
    db = get_db()
    r = db.execute("SELECT * FROM listings WHERE public_id=?", (pid,)).fetchone()
    if not r or blocks.between(db, r["owner_id"], g.user["id"]):
        raise ApiError("Listing not found", 404)
    if db.execute("DELETE FROM saved_listings WHERE user_id=? AND listing_id=?", (g.user["id"], r["id"])).rowcount:
        return jsonify({"saved": False})
    db.execute("INSERT INTO saved_listings (user_id, listing_id, created_at) VALUES (?,?,?)", (g.user["id"], r["id"], iso()))
    return jsonify({"saved": True})


@bp.get("/alerts")
@login_required()
def my_alerts():
    return jsonify([dict(r) for r in get_db().execute("SELECT id, listing_type, item, district, price_limit, min_qty, created_at FROM item_alerts "
                                                      "WHERE user_id=? ORDER BY id DESC", (g.user["id"],))])


@bp.post("/alerts")
@login_required(*TRADER_ROLES)
def add_alert():
    """Tell me when a new listing fits: buying or selling, product, district, price and quantity."""
    db, d, u = get_db(), json_body(), g.user
    ltype = field(d, "listing_type", choices=("SELL", "BUY"))
    item = field(d, "item", choices=tuple(K.ITEMS))
    if db.execute("SELECT COUNT(*) FROM item_alerts WHERE user_id=?", (u["id"],)).fetchone()[0] >= itemalerts.MAX_ALERTS:
        raise ApiError(f"You can keep up to {itemalerts.MAX_ALERTS} alerts. Remove one first.", 409)
    cur = db.execute("INSERT INTO item_alerts (user_id, listing_type, item, district, price_limit, min_qty, created_at) VALUES (?,?,?,?,?,?,?)",
                     (u["id"], ltype, item, field(d, "district", required=False, maxlen=60), field(d, "price_limit", "int", required=False, min=1, max=1000000000),
                      field(d, "min_qty", "float", required=False, min=0.5, max=1000000), iso()))
    return jsonify({"id": cur.lastrowid}), 201


@bp.delete("/alerts/<int:aid>")
@login_required()
def remove_alert(aid):
    if not get_db().execute("DELETE FROM item_alerts WHERE id=? AND user_id=?", (aid, g.user["id"])).rowcount:
        raise ApiError("Alert not found", 404)
    return jsonify({"ok": True})


@bp.post("/listings/<pid>/book")
@login_required(*TRADER_ROLES)
def book(pid):
    db, d = get_db(), json_body()
    readiness.require_ready(db, g.user)
    quantity = field(d, "quantity", "float", min=0.5)
    delivery_at = field(d, "delivery_at", "datetime", required=False)
    tx_pid = T.book(db, pid, g.user, quantity, delivery_at)
    tx = T.get_tx(db, tx_pid)
    return jsonify(T.detail(db, tx, g.user, T.relation(db, tx, g.user))), 201


@bp.post("/listings/<pid>/cancel")
@login_required()
def cancel_listing(pid):
    db = get_db()
    r = db.execute("SELECT * FROM listings WHERE public_id=? AND owner_id=?", (pid, g.user["id"])).fetchone()
    if not r:
        raise ApiError("Listing not found", 404)
    db.execute("UPDATE listings SET status='CANCELLED' WHERE id=?", (r["id"],))
    audit.log(db, "LISTING_CANCELLED", g.user["id"], None, {"listing": pid})
    return jsonify({"ok": True})
