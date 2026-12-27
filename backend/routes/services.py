"""Veterinary and agronomy services: offers, needs and bookings."""
from flask import Blueprint, g, jsonify, request

from .. import audit
from ..common import ApiError, TRADER_ROLES, field, iso, json_body, new_public_id
from ..database import get_db
from ..security import login_required
from ..services import blocks, readiness
from ..services import services as S

bp = Blueprint("services", __name__, url_prefix="/api")
MAX_OPEN = 20


@bp.get("/public/services")
def service_list():
    return jsonify(S.public())


@bp.post("/services")
@login_required(*TRADER_ROLES)
def create():
    db, d, u = get_db(), json_body(), g.user
    kind = field(d, "kind", choices=("OFFER", "NEED"))
    fld = field(d, "field", choices=tuple(S.FIELDS))
    service = field(d, "service", choices=tuple(S.SERVICES[fld]))
    if kind == "OFFER":
        S.require_provider(db, u, fld)
    else:
        readiness.require_ready(db, u, payment=False)
    raw = d.get("districts") or u["district"] or ""
    names = [str(x).strip()[:40] for x in (raw if isinstance(raw, list) else str(raw).split(","))]
    names = list(dict.fromkeys(x for x in names if x and "|" not in x and "%" not in x))
    if not names:
        raise ApiError("Choose at least one district", 422)
    if kind == "NEED":
        names = names[:1]
    if db.execute("SELECT COUNT(*) FROM service_listings WHERE owner_id=? AND status='OPEN'", (u["id"],)).fetchone()[0] >= MAX_OPEN:
        raise ApiError(f"You can have up to {MAX_OPEN} open service posts. Close one first.", 409)
    cols = {"public_id": new_public_id("SV"), "kind": kind, "owner_id": u["id"], "field": fld, "service": service,
            "title": field(d, "title", required=False, default=S.SERVICES[fld][service], maxlen=90),
            "description": field(d, "description", required=kind == "NEED", maxlen=1000), "about": field(d, "about", required=False, maxlen=120),
            "amount": field(d, "amount", required=False, maxlen=60), "price_rwf": field(d, "price_rwf", "int", required=False, min=0, max=100000000),
            "price_unit": field(d, "price_unit", required=False, default="visit", choices=tuple(S.PRICE_UNITS)), "districts": "|" + "|".join(names[:30]) + "|",
            "location_name": field(d, "location_name", required=kind == "NEED", maxlen=120), "languages": field(d, "languages", required=False, maxlen=80),
            "urgent": 1 if field(d, "urgent", "bool", required=False, default=False) else 0, "wanted_at": field(d, "wanted_at", "datetime", required=False),
            "created_at": iso()}
    cur = db.execute(f"INSERT INTO service_listings ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", tuple(cols.values()))
    r = db.execute("SELECT * FROM service_listings WHERE id=?", (cur.lastrowid,)).fetchone()
    audit.log(db, "SERVICE_LISTED", u["id"], None, {"service": r["public_id"], "kind": kind, "field": fld})
    if kind == "NEED":
        S.tell_professionals(db, r, u)
    return jsonify(S.listing_json(db, r, u)), 201


@bp.get("/services")
@login_required()
def search():
    db, u, a = get_db(), g.user, request.args
    q, args = "SELECT s.* FROM service_listings s JOIN users o ON o.id=s.owner_id WHERE 1=1", []
    if a.get("mine") == "1":
        q += " AND s.owner_id=? AND s.status!='CANCELLED'"
        args.append(u["id"])
    else:
        q += " AND s.status='OPEN' AND s.owner_id!=? AND o.account_status='active'"
        args.append(u["id"])
    if a.get("kind") in ("OFFER", "NEED"):
        q += " AND s.kind=?"
        args.append(a["kind"])
    if a.get("field") in S.FIELDS:
        q += " AND s.field=?"
        args.append(a["field"])
        if a.get("service") in S.SERVICES[a["field"]]:
            q += " AND s.service=?"
            args.append(a["service"])
    if a.get("district"):
        q += " AND s.districts LIKE ?"
        args.append("%|" + a["district"].replace("%", "").replace("_", "") + "|%")
    if a.get("urgent") == "1":
        q += " AND s.urgent=1"
    hidden = blocks.hidden_ids(db, u["id"])
    out = []
    for r in db.execute(q + " ORDER BY " + ("s.urgent DESC, " if a.get("kind") == "NEED" else "") + "s.id DESC LIMIT 200", args):
        if r["owner_id"] in hidden:
            continue
        if a.get("mine") != "1" and r["kind"] == "OFFER" and r["field"] in S.LICENCE and not readiness.has_licence(db, r["owner_id"], S.LICENCE[r["field"]]):
            continue                                        # the licence was withdrawn: the offer is not shown any more
        out.append(S.listing_json(db, r, u))
    return jsonify(out)


def _listing(db, pid):
    r = db.execute("SELECT * FROM service_listings WHERE public_id=?", (pid,)).fetchone()
    if not r or blocks.between(db, r["owner_id"], g.user["id"]):
        raise ApiError("Service not found", 404)
    return r


@bp.get("/services/<pid>")
@login_required()
def one(pid):
    db = get_db()
    r = _listing(db, pid)
    d = S.listing_json(db, r, g.user)
    if d["mine"]:
        d["answers"] = [S.booking_json(db, b, g.user, full=False) for b in db.execute("SELECT * FROM service_bookings WHERE listing_id=? ORDER BY id DESC", (r["id"],))]
    return jsonify(d)


@bp.post("/services/<pid>/close")
@login_required()
def close(pid):
    db = get_db()
    r = _listing(db, pid)
    if r["owner_id"] != g.user["id"]:
        raise ApiError("Service not found", 404)
    db.execute("UPDATE service_listings SET status='CANCELLED' WHERE id=?", (r["id"],))
    return jsonify({"ok": True})


@bp.post("/services/<pid>/book")
@login_required(*TRADER_ROLES)
def book(pid):
    """OFFER: a client asks for a visit. NEED: a professional answers with a price."""
    db, d, u = get_db(), json_body(), g.user
    r = _listing(db, pid)
    if r["kind"] == "OFFER":
        bid = S.create(db, r, u, field(d, "problem", maxlen=1000), field(d, "location_name", maxlen=120),
                       field(d, "district", required=False, default=u["district"], maxlen=40), field(d, "visit_at", "datetime", required=False))
    else:
        bid = S.create(db, r, u, r["description"], r["location_name"], r["districts"].strip("|"),
                       field(d, "visit_at", "datetime", required=False, default=r["wanted_at"]),
                       field(d, "price_rwf", "int", min=0, max=100000000), field(d, "note", required=False, maxlen=500))
    return jsonify(S.booking_json(db, S.get(db, bid, u), u)), 201


@bp.get("/bookings")
@login_required()
def bookings():
    return jsonify(S.mine(get_db(), g.user))


@bp.get("/bookings/<pid>")
@login_required()
def booking(pid):
    db = get_db()
    return jsonify(S.booking_json(db, S.get(db, pid, g.user), g.user))


@bp.post("/bookings/<pid>/<action>")
@login_required(*TRADER_ROLES)
def act(pid, action):
    db, d, u = get_db(), json_body(), g.user
    b = S.get(db, pid, u)
    if action == "quote":
        S.quote(db, b, u, field(d, "price_rwf", "int", min=0, max=100000000), field(d, "note", required=False, maxlen=500), field(d, "visit_at", "datetime", required=False))
    elif action == "accept":
        S.accept(db, b, u)
    elif action in ("decline", "cancel"):
        S.end(db, b, u, field(d, "note", required=False, maxlen=300))
    elif action == "done":
        rec = {"work_done": field(d, "work_done", maxlen=1500), "advice": field(d, "advice", required=False, maxlen=1500),
               "medicine": field(d, "medicine", required=False, maxlen=500), "next_visit": field(d, "next_visit", "datetime", required=False)}
        for k in ("wait_milk_days", "wait_meat_days", "wait_harvest_days"):
            rec[k] = field(d, k, "int", required=False, min=0, max=365)
        S.done(db, b, u, {k: v for k, v in rec.items() if v is not None})
    elif action == "pay":
        S.report_payment(db, b, u, field(d, "method", choices=("momo_code", "momo_phone", "bank", "cash")), field(d, "reference", maxlen=80))
    elif action == "confirm-payment":
        S.confirm_payment(db, b, u)
    elif action == "problem":
        S.problem(db, b, u, field(d, "note", maxlen=600))
    elif action == "solved":
        S.solved(db, b, u)
    elif action == "rate":
        S.rate(db, b, u, field(d, "stars", "int", min=1, max=5), field(d, "comment", required=False, maxlen=500))
    else:
        raise ApiError("Unknown step", 404)
    return jsonify(S.booking_json(db, S.get(db, pid, u), u))
