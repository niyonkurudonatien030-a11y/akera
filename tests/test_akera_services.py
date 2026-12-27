"""Akera: veterinary and agronomy services."""
from tests.helpers import BaseCase, jpeg


class ServiceTests(BaseCase):
    def vet(self, admin=None, **kw):
        v = self.user("vet", **kw)
        r = v.upload("/api/users/me/documents", None, data=jpeg("vet" + v.phone), doc_type="vet_licence", doc_number="RCVD" + v.phone)
        self.assertEqual(r.status_code, 201, r.get_json())
        v.doc = r.get_json()["id"]
        (admin or self.make_admin()).post(f"/api/staff/docs/{v.doc}/review", {"approve": True})
        return v

    def offer(self, api, code=201, **kw):
        r = api.post("/api/services", {"kind": "OFFER", "field": "vet", "service": "sick_visit", "price_rwf": 10000, "districts": ["Nyabihu", "Musanze"], **kw})
        self.assertEqual(r.status_code, code, r.get_json())
        return r.get_json()

    def need(self, api, **kw):
        r = api.post("/api/services", {"kind": "NEED", "field": "vet", "service": "sick_visit", "description": "My cow does not eat", "location_name": "Mukamira", **kw})
        self.assertEqual(r.status_code, 201, r.get_json())
        return r.get_json()

    def step(self, api, b, action, code=200, **kw):
        r = api.post(f"/api/bookings/{b}/{action}", kw)
        self.assertEqual(r.status_code, code, (action, r.get_json()))
        return r.get_json()

    def test_vet_offers_need_a_licence_agronomy_does_not(self):
        v = self.user("vet")
        self.assertEqual(self.offer(v, 403)["code"], "LICENCE_NEEDED")
        self.offer(self.user("agronomist"), 201, field="agronomy", service="soil")
        self.offer(self.user("agronomist"), 422, field="agronomy", service="sick_visit")
        o = self.offer(self.vet())
        self.assertEqual(o["owner"]["licences"], ["vet_licence"])

    def test_offer_from_request_to_rating(self):
        v, f, other = self.vet(), self.user("farmer"), self.user("buyer")
        o = self.offer(v)
        self.assertEqual(len(f.get("/api/services?kind=OFFER&field=vet&district=Nyabihu").get_json()), 1)
        self.assertEqual(f.get("/api/services?kind=OFFER&district=Huye").get_json(), [])
        ask = {"problem": "Cow does not eat", "location_name": "Mukamira", "district": "Huye"}
        self.assertEqual(f.post(f"/api/services/{o['id']}/book", ask).status_code, 422)          # outside the district
        b = f.post(f"/api/services/{o['id']}/book", {**ask, "district": "Nyabihu"}).get_json()
        self.assertEqual(f.post(f"/api/services/{o['id']}/book", {**ask, "district": "Nyabihu"}).status_code, 409)
        self.assertNotIn("phone", b["provider"])
        b = b["id"]
        self.assertEqual(other.get(f"/api/bookings/{b}").status_code, 404)
        self.step(f, b, "quote", 403, price_rwf=1)
        self.step(f, b, "accept", 409)
        self.step(v, b, "quote", price_rwf=12000, note="Today at 3 pm")
        self.assertIn("phone", self.step(f, b, "accept")["provider"])
        self.step(f, b, "done", 403, work_done="x")
        self.step(f, b, "pay", 409, method="cash", reference="x")
        d = self.step(v, b, "done", work_done="Treated", medicine="Antibiotic", wait_milk_days=4)
        self.assertEqual(d["record"]["wait_milk_days"], 4)
        self.step(f, b, "cancel", 409, note="too late now")
        d = self.step(f, b, "pay", method="momo_phone", reference="MP1")
        self.step(v, b, "rate", 409, stars=5)
        self.step(v, b, "confirm-payment")
        self.step(f, b, "rate", stars=5, comment="Good")
        self.step(f, b, "rate", 409, stars=1)
        p = f.get(f"/api/users/{v.me['id']}/profile").get_json()
        self.assertEqual((p["rating"]["count"], p["licences"], len(p["services"])), (1, ["vet_licence"], 1))
        self.assertEqual(v.get("/api/dashboard").get_json()["services"]["earned_rwf"], 12000)

    def test_need_gets_answers_and_one_is_chosen(self):
        admin = self.make_admin()
        v1, v2, f = self.vet(admin), self.vet(admin), self.user("farmer")
        self.offer(v1)
        n = self.need(f, urgent=True)
        self.assertTrue(any("URGENT" in x["message"] for x in v1.get("/api/notifications").get_json()))
        self.assertEqual(self.user("vet").post(f"/api/services/{n['id']}/book", {"price_rwf": 5}).status_code, 403)     # no licence
        a = v1.post(f"/api/services/{n['id']}/book", {"price_rwf": 15000}).get_json()["id"]
        b = v2.post(f"/api/services/{n['id']}/book", {"price_rwf": 12000, "note": "Tomorrow"}).get_json()["id"]
        self.assertEqual(len(f.get(f"/api/services/{n['id']}").get_json()["answers"]), 2)
        self.assertNotIn("answers", v1.get(f"/api/services/{n['id']}").get_json())
        self.step(f, b, "accept")
        self.assertEqual(v1.get(f"/api/bookings/{a}").get_json()["status"], "DECLINED")
        self.assertEqual(f.get(f"/api/services/{n['id']}").get_json()["status"], "CLOSED")
        self.step(v2, b, "cancel", 422)
        self.step(v2, b, "cancel", note="My motorbike broke")
        self.assertEqual(f.get(f"/api/services/{n['id']}").get_json()["status"], "OPEN")         # somebody else can still help

    def test_problem_and_solved(self):
        v, f = self.vet(), self.user("farmer")
        b = f.post(f"/api/services/{self.offer(v)['id']}/book", {"problem": "Sick", "location_name": "x"}).get_json()["id"]
        self.step(v, b, "quote", price_rwf=5000)
        self.step(f, b, "accept")
        self.assertEqual(self.step(f, b, "problem", note="Nobody came")["status"], "PROBLEM")
        self.step(v, b, "solved", 409)
        self.assertEqual(self.step(f, b, "solved")["status"], "AGREED")

    def test_withdrawn_licence_hides_the_offer(self):
        admin = self.make_admin()
        v, f = self.vet(admin), self.user("farmer")
        o = self.offer(v)
        admin.post(f"/api/staff/docs/{v.doc}/review", {"approve": False, "note": "Expired"})
        self.assertEqual(f.get("/api/services").get_json(), [])
        self.assertEqual(self.app.test_client().get("/api/public/home").get_json()["services"], [])
        self.assertEqual(f.post(f"/api/services/{o['id']}/book", {"problem": "Sick", "location_name": "x"}).status_code, 409)

    def test_clients_need_an_identity_document_but_no_payment_method(self):
        f = self.user("farmer", setup=False)
        self.need(f)
        self.assertEqual(self.user("agronomist", setup=False).post("/api/services", {"kind": "OFFER", "field": "agronomy", "service": "soil"}).get_json()["code"], "SETUP_NEEDED")

    def test_blocked_people_cannot_meet_in_services(self):
        v, f = self.vet(), self.user("farmer")
        o = self.offer(v)
        v.post(f"/api/users/{f.me['id']}/block")
        self.assertEqual(f.get("/api/services").get_json(), [])
        self.assertEqual(f.get(f"/api/services/{o['id']}").status_code, 404)
