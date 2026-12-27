"""Alerts for a product, saved listings and "For you"."""
from ..common import iso
from . import catalog as K
from .notifier import notify

MAX_ALERTS = 5


def tell(db, owner, lst, skip=()):
    """Called when a listing is posted: everyone whose saved search fits it gets one alert."""
    from .blocks import hidden_ids
    skip = set(skip) | {owner["id"]} | hidden_ids(db, owner["id"])
    sell = lst["listing_type"] == "SELL"
    price = "(a.price_limit IS NULL OR a.price_limit >= ?)" if sell else "(a.price_limit IS NULL OR a.price_limit <= ?)"
    rows = db.execute("SELECT DISTINCT a.user_id FROM item_alerts a JOIN users u ON u.id=a.user_id WHERE u.account_status='active' "
                      "AND a.listing_type=? AND a.item=? AND (a.district IS NULL OR a.district=?) AND (a.min_qty IS NULL OR a.min_qty<=?) AND " + price,
                      (lst["listing_type"], lst["item"], lst["district"], lst["qty_total"], lst["unit_price"])).fetchall()
    what = lst["title"] + (" for sale" if sell else " wanted")
    where = f" in {lst['district']}" if lst["district"] else ""
    for r in rows:
        if r["user_id"] not in skip:
            notify(db, r["user_id"], f"Alert: {what}{where}, {K.qty(lst['qty_total'], lst['unit'])} at {lst['unit_price']} RWF per {K.UNITS[lst['unit']][1]}.", f"#/listing/{lst['public_id']}")


def for_you(db, user, most=3):
    """Open listings that fit this person, each with the reasons in plain words. Only facts from the market and from
    the person's own deals count; nothing is bought and nothing is hidden."""
    from .blocks import hidden_ids
    hidden = hidden_ids(db, user["id"])
    follows = {r[0] for r in db.execute("SELECT followee_id FROM follows WHERE follower_id=?", (user["id"],))}
    partners, prices, wanted = set(), {}, {r[0] for r in db.execute("SELECT DISTINCT item FROM item_alerts WHERE user_id=?", (user["id"],))}
    for t in db.execute("SELECT * FROM transactions WHERE status='COMPLETED' AND (seller_id=? OR buyer_id=?) ORDER BY id DESC LIMIT 30", (user["id"], user["id"])):
        bought = t["buyer_id"] == user["id"]
        partners.add(t["seller_id"] if bought else t["buyer_id"])
        prices.setdefault(("SELL" if bought else "BUY", t["item"], t["unit"]), []).append(t["unit_price"])
    out = []
    for r in db.execute("SELECT l.*, u.is_verified FROM listings l JOIN users u ON u.id=l.owner_id WHERE l.status='OPEN' AND l.qty_left>0 "
                        "AND l.owner_id!=? AND (l.listing_type='BUY' OR json_extract(l.details_json, '$.expiry_date') IS NULL OR json_extract(l.details_json, '$.expiry_date')>=date('now')) AND u.account_status='active' AND (l.available_until IS NULL OR l.available_until>=?) "
                        "ORDER BY l.id DESC LIMIT 200", (user["id"], iso())):
        if r["owner_id"] in hidden :
            continue
        points, why = 0, []
        if user["district"] and r["district"] == user["district"]:
            points += 4
            why.append("in your district")
        if r["owner_id"] in partners:
            points += 3
            why.append("you completed a deal together")
        if r["owner_id"] in follows:
            points += 3
            why.append("you follow this person")
        past = prices.get((r["listing_type"], r["item"], r["unit"]))
        if past or r["item"] in wanted:
            points += 3
            why.append("a product you trade or follow")
        if past:
            usual = sum(past) / len(past)
            if (r["unit_price"] <= usual) if r["listing_type"] == "SELL" else (r["unit_price"] >= usual):
                points += 2
                why.append("same or better price than your usual deals")
        if why:                                 # "verified" alone is not a reason to call it a match
            if r["is_verified"]:
                points += 1
                why.append("verified")
            out.append((points, r["id"], r, why))
    out.sort(key=lambda x: (-x[0], -x[1]))
    return [(r, why) for _, _, r, why in out[:most]]
