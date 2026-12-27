"""Akera: food products, animals and farm materials on one market."""
import io
from datetime import date, timedelta

from tests.helpers import BaseCase, jpeg

SOON = (date.today() + timedelta(days=200)).isoformat()
PAST = (date.today() - timedelta(days=2)).isoformat()


class MarketTests(BaseCase):
    def sell(self, api, item, code=201, details=None, **kw):
        body = {"listing_type": "SELL", "item": item, "quantity": 10, "unit_price": 1000, "location_name": "Market", "details": details or {}, **kw}
        r = api.post("/api/listings", body)
        self.assertEqual(r.status_code, code, r.get_json())
        return r.get_json()

    def test_every_product_in_the_catalog_can_be_posted(self):
        c = self.user("farmer").get("/api/public/catalog").get_json()
        self.assertEqual(set(c["categories"]), {"food", "animals", "materials"})
        full = {"composition": "x", "registration_no": "R1", "expiry_date": SOON, "safety": "gloves", "ingredients": "maize", "form": "processed"}
        s = self.user("supplier")
        for k, item in c["items"].items():
            self.assertTrue(all(f in c["fields"] for f in item["fields"]) and all(u in c["units"] for u in item["units"]), k)
            code = 403 if item.get("licence") else 201
            extra = {"kind": item["types"][0]} if item.get("types") else {}
            self.sell(s, k, code, full, **extra)

    def test_label_details(self):
        f = self.user("farmer")
        d = {"brand": "Uwase", "standard_approved": True, "standard_name": "S-Mark", "form": "processed", "ingredients": "Maize", "expiry_date": SOON}
        self.assertIn("ID number", self.sell(f, "flour", 422, d)["error"])                    # a mark needs its ID
        out = self.sell(f, "flour", 201, {**d, "standard_id": "RSB-1", "breed": "not for flour"}, unit="bag")
        self.assertEqual(out["details"]["standard_id"], "RSB-1")
        self.assertNotIn("breed", out["details"])
        self.assertIn("Ingredients", self.sell(f, "flour", 422, {"form": "processed", "expiry_date": SOON})["error"])
        self.assertIn("expiry", self.sell(f, "flour", 422, {**d, "standard_id": "1", "expiry_date": PAST})["error"])
        self.sell(f, "flour", 422, unit="head")                                                # flour is not counted in animals

    def test_animals_have_kinds_and_whole_numbers(self):
        f, b = self.user("farmer"), self.user("buyer")
        self.sell(f, "cattle", 422)                                                             # cow, heifer, bull ... must be chosen
        self.sell(f, "cattle", 422, kind="Layer")
        self.sell(f, "cattle", 422, kind="Heifer", quantity=1.5)
        lst = self.sell(f, "cattle", 201, {"breed": "Ankole", "sex": "female"}, kind="Heifer", quantity=3, unit_price=800000)
        self.assertEqual((lst["title"], lst["unit"]), ("Heifer", "head"))
        self.assertEqual(b.post(f"/api/listings/{lst['id']}/book", {"quantity": 1.5}).status_code, 422)
        tx = b.post(f"/api/listings/{lst['id']}/book", {"quantity": 2}).get_json()
        self.assertEqual((tx["total_value"], tx["kind"], tx["details"]["breed"]), (1600000, "Heifer", "Ankole"))
        f.post(f"/api/transactions/{tx['id']}/confirm")
        codes = lambda: [x["code"] for x in b.get(f"/api/transactions/{tx['id']}/checks").get_json()["findings"]]
        self.assertIn("NO_MOVEMENT_PERMIT", codes())
        self.photo(f, tx["id"], "movement_permit")
        self.assertNotIn("NO_MOVEMENT_PERMIT", codes())

    def test_pesticides_and_animal_medicines_need_an_approved_licence(self):
        s, owner = self.user("supplier"), self.make_admin()
        d = {"composition": "cypermethrin 5%", "registration_no": "R-1", "expiry_date": SOON, "safety": "Gloves and mask"}
        self.assertEqual(self.sell(s, "pesticides", 403, d)["code"], "LICENCE_NEEDED")
        r = s.upload("/api/users/me/documents", None, data=jpeg("lic"), doc_type="agrochemical_licence", doc_number="RICA-77")
        self.assertEqual(r.status_code, 201, r.get_json())
        self.sell(s, "pesticides", 403, d)                                                      # waiting for review is not enough
        owner.post(f"/api/staff/docs/{r.get_json()['id']}/review", {"approve": True})
        self.assertFalse(s.get("/api/auth/me").get_json()["user"]["is_verified"])              # a licence is not an identity check
        self.sell(s, "pesticides", 422, {**d, "registration_no": ""})
        self.sell(s, "pesticides", 201, d, unit="bottle")
        self.sell(s, "vet_medicines", 403, d)                                                   # another licence
        want = self.user("farmer").post("/api/listings", {"listing_type": "BUY", "item": "pesticides", "quantity": 1, "unit": "bottle", "unit_price": 9000, "location_name": "x"}).get_json()
        self.assertEqual(self.user("buyer").post(f"/api/listings/{want['id']}/book", {"quantity": 1}).status_code, 403)
        self.assertEqual(s.post(f"/api/listings/{want['id']}/book", {"quantity": 1}).status_code, 201)

    def test_filters_and_search(self):
        f, b = self.user("farmer"), self.user("buyer")
        self.sell(f, "beans", title="Climbing beans", unit="kg")
        self.sell(f, "goats", kind="Kid")
        self.sell(f, "drinks", details={"use": "drinkable", "form": "processed", "ingredients": "passion fruit", "expiry_date": SOON}, unit="bottle")
        n = lambda q: [x["item"] for x in b.get("/api/listings?" + q).get_json()]
        self.assertEqual(n("category=animals"), ["goats"])
        self.assertEqual(n("item=beans"), ["beans"])
        self.assertEqual(n("use=drinkable"), ["drinks"])
        self.assertEqual(n("form=processed"), ["drinks"])
        self.assertEqual(n("q=passion"), ["drinks"])
        self.assertEqual(n("q=climbing"), ["beans"])
        self.assertEqual(n("q=%25"), n(""))
        self.assertEqual(n("standard=1"), [])

    def test_expired_goods_disappear_and_cannot_be_booked(self):
        from backend.database import connect
        f, b = self.user("farmer"), self.user("buyer")
        lst = self.sell(f, "flour", 201, {"form": "processed", "ingredients": "Maize", "expiry_date": SOON})
        con = connect(str(self.tmp / "t.db"))
        con.execute("UPDATE listings SET details_json=json_set(details_json,'$.expiry_date',?)", (PAST,))
        con.close()
        self.assertEqual(b.get("/api/listings").get_json(), [])
        self.assertEqual(self.app.test_client().get("/api/public/home").get_json()["hot_deals"], [])
        self.assertEqual(b.post(f"/api/listings/{lst['id']}/book", {"quantity": 1}).status_code, 409)

    def deal(self, f, b, item="beans", qty=5, **kw):
        lst = self.sell(f, item, **kw)
        tx = b.post(f"/api/listings/{lst['id']}/book", {"quantity": qty}).get_json()["id"]
        f.post(f"/api/transactions/{tx}/confirm")
        f.post(f"/api/transactions/{tx}/transport/self")
        return tx

    def check(self, api, tx, stage, **kw):
        return api.post(f"/api/transactions/{tx}/quality", {"stage": stage, "evidence_id": self.photo(api, tx), **kw})

    def test_whole_deal_without_a_lactometer(self):
        f, b = self.user("farmer"), self.user("buyer")
        tx = self.deal(f, b)
        self.assertEqual(self.check(f, tx, "PICKUP").status_code, 422)                          # as described: yes or no is needed
        r = self.check(f, tx, "PICKUP", as_described=True, counted=5).get_json()
        self.assertEqual((r["result"], r["transaction_status"]), ("AS_DESCRIBED", "IN_TRANSIT"))
        f.post(f"/api/transactions/{tx}/arrived", {"code": self.tx(b, tx)["handover"]["code"]})
        self.assertEqual(self.check(b, tx, "ARRIVAL", as_described=True).status_code, 201)
        self.assertEqual(b.post(f"/api/transactions/{tx}/decision", {"decision": "accept", "accepted_qty": 6}).status_code, 422)
        d = b.post(f"/api/transactions/{tx}/decision", {"decision": "accept", "accepted_qty": 4.5}).get_json()
        self.assertEqual((d["payments"][0]["purpose"], d["payments"][0]["amount_due_rwf"]), ("GOODS", 4500))
        pdf = b.get(f"/api/transactions/{tx}/export.pdf")
        self.assertEqual(pdf.status_code, 200)
        self.assertIn(b"beans", pdf.data.lower())
        a = f.get("/api/analytics").get_json()
        self.assertEqual((a["top_products"][0]["item"], a["top_products"][0]["quantity"]), ("beans", 4.5))

    def test_goods_that_do_not_match_wait_for_the_buyer(self):
        f, b = self.user("farmer"), self.user("buyer")
        tx = self.deal(f, b)
        self.assertEqual(self.check(f, tx, "PICKUP", as_described=False).status_code, 422)       # say what is wrong
        r = self.check(f, tx, "PICKUP", as_described=False, note="Beans are wet").get_json()
        self.assertEqual((r["result"], r["transaction_status"]), ("NOT_AS_DESCRIBED", "AGREED"))
        self.assertIn("waive_quality", self.tx(b, tx)["actions"])
        self.assertEqual(b.post(f"/api/transactions/{tx}/quality/waive", {"note": "I take them"}).get_json()["status"], "IN_TRANSIT")

    def test_too_warm(self):
        f, b = self.user("farmer"), self.user("buyer")
        tx = self.deal(f, b, "meat", max_temperature_c=5)
        self.assertEqual(self.check(f, tx, "PICKUP", as_described=True, temperature_c=12).get_json()["result"], "OUTSIDE_AGREED_RANGE")

    def test_photos(self):
        from PIL import Image
        f, b = self.user("farmer"), self.user("buyer")
        lst = self.sell(f, "goats", kind="Kid")
        buf = io.BytesIO()
        Image.new("RGB", (80, 60), (200, 90, 40)).save(buf, "JPEG")
        up = lambda api, data: api.c.post(f"/api/listings/{lst['id']}/photos", data={"photo": (io.BytesIO(data), "a.jpg")}, headers=api.h, content_type="multipart/form-data")
        self.assertEqual(up(b, buf.getvalue()).status_code, 404)
        self.assertGreaterEqual(up(f, b"not a photo").status_code, 400)
        for _ in range(4):
            self.assertEqual(up(f, buf.getvalue()).status_code, 201)
        self.assertEqual(up(f, buf.getvalue()).status_code, 409)
        ids = b.get(f"/api/listings/{lst['id']}").get_json()["photos"]
        self.assertEqual(len(ids), 4)
        self.assertEqual(self.app.test_client().get(f"/api/listing-photos/{ids[0]}").status_code, 200)
        self.assertEqual(f.delete(f"/api/listings/{lst['id']}/photos/{ids[0]}").status_code, 200)
        f.post(f"/api/listings/{lst['id']}/cancel")
        self.assertEqual(self.app.test_client().get(f"/api/listing-photos/{ids[1]}").status_code, 404)

    def test_a_driver_sees_jobs_and_own_trades(self):
        f, d = self.user("farmer"), self.user("driver")
        lst = self.sell(f, "beans")
        d.post(f"/api/listings/{lst['id']}/book", {"quantity": 2})
        self.assertEqual(len(d.get("/api/transactions").get_json()), 1)

    def test_visitors_never_see_the_sellers_own_words(self):
        f = self.user("farmer", name="Alice Mukamana")
        self.sell(f, "beans", title="Call Alice 0788999111")
        text = self.app.test_client().get("/api/public/home").get_data(as_text=True)
        self.assertNotIn("Alice", text)
        self.assertNotIn("0788999111", text)
