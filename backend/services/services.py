"""Services: veterinary and agronomy work, offered or looked for.

  OFFER: a professional posts what they do, the price and the districts they cover. A client asks for a visit
         (REQUESTED), the professional answers with a price (QUOTED), the client accepts (AGREED).
  NEED:  a farmer posts what is needed. Professionals send a price (QUOTED), the farmer accepts one (AGREED).
  Then:  the professional records the work (DONE), the client reports the payment, the professional confirms it
         (COMPLETED). Either side can say there is a problem (PROBLEM) until it is solved.
Veterinary work can only be offered with a veterinary licence that staff approved. Akera holds no money."""
import json

from .. import audit
from ..common import ApiError, iso, new_public_id
from . import blocks, readiness
from .notifier import notify

FIELDS = {"vet": "Veterinary", "agronomy": "Agronomy"}
SERVICES = {
    "vet": {"sick_visit": "Visit a sick animal", "vaccination": "Vaccination", "deworming": "Deworming and tick control",
            "insemination": "Artificial insemination", "pregnancy": "Pregnancy check", "birth": "Help with a birth",
            "surgery": "Surgery, castration, dehorning", "hooves": "Hoof care", "herd_plan": "Herd health plan and advice",
            "health_document": "Health check and documents before moving or selling animals", "other": "Other veterinary work"},
    "agronomy": {"soil": "Soil test and advice", "crop_plan": "Crop plan for the season", "planting": "Land preparation and planting",
                 "pests": "Pest and disease check", "spraying": "Safe spraying", "fertiliser": "Fertiliser advice",
                 "irrigation": "Irrigation design and repair", "pruning": "Pruning and grafting", "harvest": "Harvest and storage",
                 "training": "Training for a group", "other": "Other agronomy work"}}
PRICE_UNITS = {"visit": "visit", "animal": "animal", "hectare": "hectare", "hour": "hour", "day": "day", "sample": "sample"}
LICENCE = {"vet": "vet_licence"}
OPEN = ("REQUESTED", "QUOTED", "AGREED", "DONE", "PROBLEM")


def public():
    return {"fields": FIELDS, "services": SERVICES, "price_units": PRICE_UNITS}


def require_provider(db, user, fld):
    readiness.require_ready(db, user)
    if fld in LICENCE:
        readiness.require_licence(db, user, LICENCE[fld], "Offering veterinary services")


# ---------------- listings ----------------
def _person(db, uid, phone=False):
    u = db.execute("SELECT id, public_id, full_name, business_name, role, district, is_verified, phone FROM users WHERE id=?", (uid,)).fetchone()
    d = {"id": u["public_id"], "name": u["business_name"] or u["full_name"], "full_name": u["full_name"], "role": u["role"], "district": u["district"],
         "is_verified": bool(u["is_verified"]), "licences": readiness.licences(db, uid)}
    if phone:
        d["phone"] = u["phone"]
    return d


def listing_json(db, r, viewer=None):
    from ..routes.community import rating_of
    done = db.execute("SELECT COUNT(*) FROM service_bookings WHERE provider_id=? AND status='COMPLETED'", (r["owner_id"],)).fetchone()[0]
    d = {"id": r["public_id"], "kind": r["kind"], "field": r["field"], "field_label": FIELDS[r["field"]], "service": r["service"],
         "service_label": SERVICES[r["field"]][r["service"]], "title": r["title"], "description": r["description"], "about": r["about"],
         "amount": r["amount"], "price_rwf": r["price_rwf"], "price_unit": r["price_unit"], "districts": r["districts"].strip("|").split("|"),
         "location_name": r["location_name"], "languages": r["languages"], "urgent": bool(r["urgent"]), "wanted_at": r["wanted_at"],
         "status": r["status"], "created_at": r["created_at"]}
    if viewer is not None:
        d["owner"] = {**_person(db, r["owner_id"]), "rating": rating_of(db, r["owner_id"]), "services_done": done}
        d["mine"] = r["owner_id"] == viewer["id"]
        d["can_answer"] = r["status"] == "OPEN" and not d["mine"] and viewer["role"] != "admin"
    return d


def public_offers(db):
    """Homepage: no names or phone numbers, only the service, the district, the price and the licence badge."""
    out = []
    for r in db.execute("SELECT s.* FROM service_listings s JOIN users u ON u.id=s.owner_id WHERE s.status='OPEN' AND s.kind='OFFER' "
                        "AND u.account_status='active' ORDER BY s.id DESC LIMIT 20"):
        d = listing_json(db, r)
        out.append({**{k: d[k] for k in ("id", "field", "service_label", "price_rwf", "price_unit", "districts", "urgent")},
                    "licensed": r["field"] != "vet" or readiness.has_licence(db, r["owner_id"], "vet_licence")})
    return [x for x in out if x["licensed"]]


def tell_professionals(db, need, owner):
    """A new need: tell members who offer this kind of work in that district (at most 40)."""
    skip = blocks.hidden_ids(db, owner["id"]) | {owner["id"]}
    for r in db.execute("SELECT DISTINCT s.owner_id FROM service_listings s JOIN users u ON u.id=s.owner_id WHERE s.kind='OFFER' AND s.status='OPEN' "
                        "AND s.field=? AND s.districts LIKE ? AND u.account_status='active' LIMIT 40", (need["field"], f"%{need['districts']}%")).fetchall():
        if r[0] not in skip:
            notify(db, r[0], f"{'URGENT: ' if need['urgent'] else ''}{need['title']} needed in {need['districts'].strip('|')}. Answer with your price.",
                   f"#/service/{need['public_id']}")


# ---------------- bookings ----------------
def _event(db, b_id, actor, action, note=None):
    db.execute("INSERT INTO service_events (booking_id, actor_id, action, note, created_at) VALUES (?,?,?,?,?)", (b_id, actor, action, note, iso()))
    audit.log(db, "SERVICE_" + action, actor, None, {"booking": db.execute("SELECT public_id FROM service_bookings WHERE id=?", (b_id,)).fetchone()[0]})


def _set(db, b, **cols):
    cols["updated_at"] = iso()
    db.execute(f"UPDATE service_bookings SET {', '.join(k + '=?' for k in cols)} WHERE id=?", (*cols.values(), b["id"]))


def _tell(db, uid, b, text):
    notify(db, uid, f"{b['title']} ({b['public_id']}): {text}", f"#/booking/{b['public_id']}")


def get(db, pid, user):
    b = db.execute("SELECT * FROM service_bookings WHERE public_id=?", (pid,)).fetchone()
    from ..staff import can
    if not b or not (user["id"] in (b["provider_id"], b["client_id"]) or can(user, "deals.view")):
        raise ApiError("Booking not found", 404)
    return b


def create(db, lst, user, problem, place, district, visit_at, price=None, note=None):
    if lst["status"] != "OPEN" or blocks.between(db, lst["owner_id"], user["id"]):
        raise ApiError("This service is no longer open", 409)
    if lst["owner_id"] == user["id"]:
        raise ApiError("This is your own listing", 409)
    if db.execute("SELECT 1 FROM service_bookings WHERE listing_id=? AND ? IN (provider_id, client_id) AND status IN ('REQUESTED','QUOTED','AGREED')",
                  (lst["id"], user["id"])).fetchone():
        raise ApiError("You already have an open booking for this. See My bookings.", 409)
    offer = lst["kind"] == "OFFER"
    if offer:
        readiness.require_ready(db, user, payment=False)
        if lst["field"] in LICENCE and not readiness.has_licence(db, lst["owner_id"], LICENCE[lst["field"]]):
            raise ApiError("This professional's licence is no longer valid on Akera", 409)
        if district not in lst["districts"].strip("|").split("|"):
            raise ApiError("This professional does not work in that district", 422)
    else:
        require_provider(db, user, lst["field"])
    pid, ts = new_public_id("SB"), iso()
    status = "REQUESTED" if offer else "QUOTED"
    cur = db.execute("INSERT INTO service_bookings (public_id, listing_id, provider_id, client_id, field, service, title, problem, location_name, district, "
                     "visit_at, price_rwf, price_note, status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (pid, lst["id"], lst["owner_id"] if offer else user["id"], user["id"] if offer else lst["owner_id"], lst["field"], lst["service"],
                      lst["title"], problem, place, district, visit_at, price, note, status, ts, ts))
    b = db.execute("SELECT * FROM service_bookings WHERE id=?", (cur.lastrowid,)).fetchone()
    _event(db, b["id"], user["id"], status)
    _tell(db, lst["owner_id"], b, "somebody asks for a visit. Answer with your price." if offer else f"new answer, {price:,} RWF. See it and accept or decline.")
    return pid


def _need(b, user, side, states, message):
    if b[side + "_id"] != user["id"]:
        raise ApiError(f"Only the {'professional' if side == 'provider' else 'client'} can do this", 403)
    if b["status"] not in states:
        raise ApiError(message, 409)


def quote(db, b, user, price, note, visit_at):
    _need(b, user, "provider", ("REQUESTED", "QUOTED"), "The price can only change before the client accepts it")
    require_provider(db, user, b["field"])
    _set(db, b, status="QUOTED", price_rwf=price, price_note=note, visit_at=visit_at or b["visit_at"])
    _event(db, b["id"], user["id"], "QUOTED", f"{price:,} RWF" + (f" - {note}" if note else ""))
    _tell(db, b["client_id"], b, f"the price is {price:,} RWF. Accept or decline.")


def accept(db, b, user):
    _need(b, user, "client", ("QUOTED",), "There is no price waiting for your answer")
    if b["field"] in LICENCE and not readiness.has_licence(db, b["provider_id"], LICENCE[b["field"]]):
        raise ApiError("This professional's licence is no longer valid on Akera", 409)
    _set(db, b, status="AGREED")
    _event(db, b["id"], user["id"], "AGREED", f"{b['price_rwf']:,} RWF")
    _tell(db, b["provider_id"], b, "the client accepted your price. Phone numbers are now visible to both of you.")
    lst = db.execute("SELECT * FROM service_listings WHERE id=?", (b["listing_id"],)).fetchone()
    if lst["kind"] == "NEED":                    # one answer was chosen: close the need and tell the others
        db.execute("UPDATE service_listings SET status='CLOSED' WHERE id=?", (lst["id"],))
        for o in db.execute("SELECT * FROM service_bookings WHERE listing_id=? AND id!=? AND status='QUOTED'", (lst["id"], b["id"])).fetchall():
            _set(db, o, status="DECLINED")
            _event(db, o["id"], user["id"], "DECLINED", "Another answer was chosen")
            _tell(db, o["provider_id"], o, "the client chose another answer.")


def end(db, b, user, note):
    """Decline before the agreement, cancel after it (a reason is needed)."""
    if user["id"] not in (b["provider_id"], b["client_id"]):
        raise ApiError("Booking not found", 404)
    if b["status"] not in ("REQUESTED", "QUOTED", "AGREED"):
        raise ApiError("The work is done, so the booking can no longer be cancelled. Say there is a problem instead.", 409)
    agreed = b["status"] == "AGREED"
    if agreed and (not note or len(note) < 5):
        raise ApiError("Write why you cancel", 422)
    status = "CANCELLED" if agreed else "DECLINED"
    _set(db, b, status=status)
    _event(db, b["id"], user["id"], status, note)
    _tell(db, b["client_id"] if user["id"] == b["provider_id"] else b["provider_id"], b, ("cancelled. Reason: " + note) if agreed else "declined.")
    if agreed:                                  # the need is open again so that somebody else can help
        db.execute("UPDATE service_listings SET status='OPEN' WHERE id=? AND kind='NEED' AND status='CLOSED'", (b["listing_id"],))


def done(db, b, user, record):
    _need(b, user, "provider", ("AGREED",), "Record the work after the client accepted the price")
    _set(db, b, status="DONE", record_json=json.dumps(record, ensure_ascii=False), done_at=iso())
    _event(db, b["id"], user["id"], "DONE")
    wait = max(record.get("wait_milk_days") or 0, record.get("wait_meat_days") or 0, record.get("wait_harvest_days") or 0)
    _tell(db, b["client_id"], b, "the work is recorded. Read the advice" + (f" and the {wait} days to wait before selling" if wait else "") + ", then report your payment.")


def report_payment(db, b, user, method, reference):
    _need(b, user, "client", ("DONE",), "Payment is reported after the work is done")
    _set(db, b, paid_reported_at=iso(), paid_method=method, paid_reference=reference)
    _event(db, b["id"], user["id"], "PAYMENT_REPORTED", f"{method} {reference}")
    _tell(db, b["provider_id"], b, "the client says they paid. Check your own balance, then confirm.")


def confirm_payment(db, b, user):
    _need(b, user, "provider", ("DONE",), "There is no payment to confirm")
    _set(db, b, status="COMPLETED")
    _event(db, b["id"], user["id"], "COMPLETED")
    _tell(db, b["client_id"], b, "payment confirmed. You can now rate the service.")


def problem(db, b, user, note):
    if user["id"] not in (b["provider_id"], b["client_id"]):
        raise ApiError("Booking not found", 404)
    if b["status"] not in ("AGREED", "DONE"):
        raise ApiError("A problem can be written after the price is accepted and before the payment is confirmed", 409)
    _set(db, b, status="PROBLEM", status_before_problem=b["status"], problem_by=user["id"], problem_note=note)
    _event(db, b["id"], user["id"], "PROBLEM", note)
    _tell(db, b["client_id"] if user["id"] == b["provider_id"] else b["provider_id"], b, "the other person says there is a problem: " + note)


def solved(db, b, user):
    if b["status"] != "PROBLEM" or b["problem_by"] != user["id"]:
        raise ApiError("Only the person who wrote the problem can mark it as solved", 409)
    _set(db, b, status=b["status_before_problem"], problem_by=None)
    _event(db, b["id"], user["id"], "SOLVED")
    _tell(db, b["client_id"] if user["id"] == b["provider_id"] else b["provider_id"], b, "the problem is marked as solved.")


def rate(db, b, user, stars, comment):
    if b["status"] != "COMPLETED" or user["id"] not in (b["provider_id"], b["client_id"]):
        raise ApiError("You can rate after the booking is completed", 409)
    if db.execute("SELECT 1 FROM service_ratings WHERE booking_id=? AND from_user_id=?", (b["id"], user["id"])).fetchone():
        raise ApiError("You already rated this booking", 409)
    to = b["client_id"] if user["id"] == b["provider_id"] else b["provider_id"]
    db.execute("INSERT INTO service_ratings (booking_id, from_user_id, to_user_id, stars, comment, created_at) VALUES (?,?,?,?,?,?)",
               (b["id"], user["id"], to, stars, comment, iso()))
    _tell(db, to, b, f"you received a {stars}-star rating.")


def booking_json(db, b, user, full=True):
    me_pro, me_client = b["provider_id"] == user["id"], b["client_id"] == user["id"]
    show = b["status"] in ("AGREED", "DONE", "COMPLETED", "PROBLEM") and (me_pro or me_client)
    d = {"id": b["public_id"], "field": b["field"], "field_label": FIELDS[b["field"]], "service": b["service"], "service_label": SERVICES[b["field"]][b["service"]],
         "title": b["title"], "status": b["status"], "price_rwf": b["price_rwf"], "price_note": b["price_note"], "visit_at": b["visit_at"],
         "district": b["district"], "location_name": b["location_name"], "i_am": "provider" if me_pro else "client" if me_client else "staff",
         "provider": _person(db, b["provider_id"], show), "client": _person(db, b["client_id"], show), "created_at": b["created_at"], "updated_at": b["updated_at"]}
    if not full:
        return d
    st, acts = b["status"], []
    if me_pro and st in ("REQUESTED", "QUOTED"):
        acts.append("quote")
    if me_client and st == "QUOTED":
        acts.append("accept")
    if (me_pro or me_client) and st in ("REQUESTED", "QUOTED"):
        acts.append("decline")
    if me_pro and st == "AGREED":
        acts.append("done")
    if me_client and st == "DONE" and b["price_rwf"]:
        acts.append("pay")
    if me_pro and st == "DONE":
        acts.append("confirm_payment")
    if (me_pro or me_client) and st == "AGREED":
        acts.append("cancel")
    if (me_pro or me_client) and st in ("AGREED", "DONE"):
        acts.append("problem")
    if st == "PROBLEM" and b["problem_by"] == user["id"]:
        acts.append("solved")
    rated = db.execute("SELECT 1 FROM service_ratings WHERE booking_id=? AND from_user_id=?", (b["id"], user["id"])).fetchone()
    if (me_pro or me_client) and st == "COMPLETED" and not rated:
        acts.append("rate")
    d.update({"problem": b["problem"], "record": json.loads(b["record_json"]) if b["record_json"] else None, "done_at": b["done_at"],
              "paid_reported_at": b["paid_reported_at"], "paid_method": b["paid_method"], "paid_reference": b["paid_reference"],
              "problem_note": b["problem_note"] if st == "PROBLEM" else None, "actions": acts,
              "listing": db.execute("SELECT public_id FROM service_listings WHERE id=?", (b["listing_id"],)).fetchone()[0],
              "pay_to": [dict(m) for m in db.execute("SELECT method_type, label, account_value FROM payment_methods WHERE user_id=? AND is_active=1",
                                                     (b["provider_id"],))] if me_client and st == "DONE" else [],
              "ratings": [dict(r) for r in db.execute("SELECT a.full_name AS from_name, r.stars, r.comment, r.created_at FROM service_ratings r "
                                                      "JOIN users a ON a.id=r.from_user_id WHERE r.booking_id=? ORDER BY r.id", (b["id"],))],
              "history": [dict(e) for e in db.execute("SELECT e.action, e.note, e.created_at, u.full_name AS actor FROM service_events e LEFT JOIN users u "
                                                      "ON u.id=e.actor_id WHERE e.booking_id=? ORDER BY e.id", (b["id"],))]})
    return d


def mine(db, user):
    return [booking_json(db, b, user, full=False) for b in db.execute(
        "SELECT * FROM service_bookings WHERE ? IN (provider_id, client_id) ORDER BY updated_at DESC, id DESC LIMIT 200", (user["id"],))]


def stats(db, user):
    n = lambda sql: db.execute(sql, (user["id"],)).fetchone()[0]
    marks = "('REQUESTED','QUOTED','AGREED','DONE','PROBLEM')"
    return {"open": n(f"SELECT COUNT(*) FROM service_bookings WHERE ? IN (provider_id, client_id) AND status IN {marks}"),
            "completed": n("SELECT COUNT(*) FROM service_bookings WHERE ? IN (provider_id, client_id) AND status='COMPLETED'"),
            "earned_rwf": n("SELECT COALESCE(SUM(price_rwf),0) FROM service_bookings WHERE provider_id=? AND status='COMPLETED'"),
            "paid_rwf": n("SELECT COALESCE(SUM(price_rwf),0) FROM service_bookings WHERE client_id=? AND status='COMPLETED'"),
            "licences": readiness.licences(db, user["id"])}


def todo(db, user):
    out = []
    for b in db.execute("SELECT * FROM service_bookings WHERE ? IN (provider_id, client_id) AND status IN ('REQUESTED','QUOTED','AGREED','DONE') ORDER BY id", (user["id"],)):
        pro, text = b["provider_id"] == user["id"], None
        if b["status"] == "REQUESTED" and pro:
            text = "answer with your price"
        elif b["status"] == "QUOTED" and not pro:
            text = "accept or decline the price"
        elif b["status"] == "DONE" and not pro and b["price_rwf"] and not b["paid_reported_at"]:
            text = "report your payment"
        elif b["status"] == "DONE" and pro and b["paid_reported_at"]:
            text = "confirm the payment"
        if text:
            out.append({"text": f"{b['title']}: {text}", "link": f"#/booking/{b['public_id']}"})
    return out
