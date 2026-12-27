"""Regenerates database/sample_data.sql.  All people, marks and numbers are FICTIONAL.   python scripts/make_sample_data.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from werkzeug.security import generate_password_hash  # noqa: E402

PW = "Demo1234!"
H = generate_password_hash(PW)
STAFF_PW = "Demo#Staff2026"          # staff passwords need 12+ characters with a-z, A-Z, 0-9 and a symbol
NOW = "2026-12-20T08:00:00Z"
users = [  # public_id, name, phone, role, business, district, sector, lat, lon, coop, vehicle, verified
    ("U-DEMO0001", "System Admin (demo)", "+250788000001", "admin", None, "Nyarugenge", None, None, None, None, None, 1),
    ("U-DEMO0002", "Alice Mukamana (demo)", "+250788000002", "farmer", "Mukamana Farm", "Nyabihu", "Mukamira", -1.6500, 29.5000, 1, None, 1),
    ("U-DEMO0003", "Jean Bosco Habimana (demo)", "+250788000003", "farmer", None, "Musanze", "Kinigi", -1.4400, 29.5900, 1, None, 0),
    ("U-DEMO0004", "Kabeza Foods Ltd (demo)", "+250788000004", "buyer", "Kabeza Foods", "Gasabo", "Kimironko", -1.9500, 30.1100, None, None, 1),
    ("U-DEMO0005", "Eric Niyonsenga (demo)", "+250788000005", "buyer", "Niyonsenga Shop", "Musanze", "Muhoza", -1.4990, 29.6340, None, None, 0),
    ("U-DEMO0006", "Patrick Uwimana (demo)", "+250788000006", "driver", None, "Nyabihu", "Mukamira", None, None, None, "motorcycle", 1),
    ("U-DEMO0007", "Claudine Ingabire (demo)", "+250788000007", "driver", None, "Musanze", "Muhoza", None, None, None, "truck", 0),
    ("U-DEMO0008", "Marie Uwase (demo)", "+250788000008", "collector", "Uwase Collection", "Rubavu", "Gisenyi", -1.7020, 29.2570, None, None, 0),
    ("U-DEMO0009", "Virunga Farmers Cooperative (demo)", "+250788000009", "coop_admin", "Virunga Farmers Cooperative (demo)", "Musanze", None, None, None, 1, None, 1),
    ("U-DEMO0010", "Dr Solange Mutesi (demo)", "+250788000010", "vet", "Mutesi Animal Care", "Musanze", "Cyuve", -1.4900, 29.6500, None, None, 1),
    ("U-DEMO0011", "Emmanuel Nshimiye (demo)", "+250788000011", "agronomist", None, "Nyabihu", "Jenda", None, None, None, None, 1),
    ("U-DEMO0012", "Agro Tools Shop (demo)", "+250788000012", "supplier", "Agro Tools Shop", "Nyarugenge", "Nyabugogo", -1.9400, 30.0450, None, None, 1),
]
q = lambda v: "NULL" if v is None else (str(v) if isinstance(v, (int, float)) else "'" + v.replace("'", "''") + "'")
out = ["-- Akera SAMPLE DATA. Every person, phone number, business and standard mark below is FICTIONAL.",
       f"-- Demo password for all users: {PW}   Demo staff (staff page): admin / {STAFF_PW}", "PRAGMA foreign_keys = ON;", "BEGIN;",
       f"INSERT INTO cooperatives (id, name, district, created_at) VALUES (1, 'Virunga Farmers Cooperative (demo)', 'Musanze', '{NOW}');"]
for i, u in enumerate(users, 1):
    out.append("INSERT INTO users (id, public_id, full_name, phone, password_hash, role, business_name, district, sector, latitude, longitude, "
               "cooperative_id, vehicle_type, is_verified, consent_at, created_at, updated_at) VALUES "
               f"({i}, {q(u[0])}, {q(u[1])}, {q(u[2])}, {q(H)}, {q(u[3])}, {q(u[4])}, {q(u[5])}, {q(u[6])}, {q(u[7])}, {q(u[8])}, {q(u[9])}, {q(u[10])}, {u[11]}, '{NOW}', '{NOW}', '{NOW}');")
methods = [(2, "momo_code", "Alice MoMo Pay", "100200"), (3, "momo_phone", "Jean Bosco MoMo", "0788000003"), (4, "bank", "Kabeza Foods bank", "ACC-DEMO-0004"),
           (5, "momo_phone", "Eric MoMo", "0788000005"), (6, "momo_phone", "Patrick MoMo", "0788000006"), (7, "momo_phone", "Claudine MoMo", "0788000007"),
           (8, "bank", "Uwase e-banking", "ACC-DEMO-0008"), (9, "momo_code", "Virunga Coop MoMo Pay", "300400"), (10, "momo_phone", "Solange MoMo", "0788000010"),
           (11, "momo_phone", "Emmanuel MoMo", "0788000011"), (12, "momo_code", "Agro Tools MoMo Pay", "500600")]
for uid, t, label, val in methods:
    out.append(f"INSERT INTO payment_methods (user_id, method_type, label, account_value, created_at) VALUES ({uid}, '{t}', {q(label)}, {q(val)}, '{NOW}');")

# id, type, owner, category, item, kind, title, unit, qty, price, place, district, lat, lon, details, days to expiry, extra columns
L = [
    ("SELL", 2, "food", "milk", None, "Fresh cow milk", "litre", 120, 400, "Mukamira collection point", "Nyabihu", -1.65, 29.5,
     {"brand": "Mukamana Farm", "use": "drinkable", "form": "perishable", "quality_grade": "Morning milk, tested", "storage": "Closed clean cans, 4 °C"}, None,
     {"min_lactometer": 1.026, "max_lactometer": 1.034, "max_temperature_c": 25, "max_transit_minutes": 180, "terms": "Pickup before 8 am. Bring clean cans."}),
    ("SELL", 3, "food", "roots", None, "Kinigi potatoes", "bag", 80, 42000, "Kinigi centre", "Musanze", -1.44, 29.59,
     {"brand": "Volcano potatoes", "use": "eatable", "form": "raw", "variety": "Kinigi", "package_size": "100 kg bag", "quality_grade": "Sorted, no cuts", "storage": "Dark, dry place"}, None, {}),
    ("SELL", 9, "food", "beans", None, "Climbing beans", "kg", 900, 1150, "Cooperative store", "Musanze", None, None,
     {"brand": "Virunga beans", "use": "eatable", "form": "raw", "quality_grade": "Dry, cleaned", "package_size": "25 kg and 50 kg"}, None, {}),
    ("SELL", 8, "food", "flour", None, "Maize flour 5 kg", "pack", 300, 4500, "Gisenyi shop", "Rubavu", -1.702, 29.257,
     {"brand": "Uwase Flour (demo)", "standard_approved": True, "standard_name": "S-Mark (demo)", "standard_id": "DEMO-0001", "package_size": "5 kg", "use": "eatable",
      "form": "processed", "ingredients": "Maize, vitamins and iron", "safety": "Cook before eating", "storage": "Dry, off the ground"}, 180, {}),
    ("SELL", 2, "food", "flowers", None, "Cut roses", "bunch", 60, 2500, "Mukamira", "Nyabihu", -1.65, 29.5,
     {"use": "other", "form": "perishable", "quality_grade": "20 stems, red and white"}, None, {"max_transit_minutes": 240}),
    ("SELL", 3, "animals", "cattle", "Heifer", "Friesian cross heifer", "head", 2, 850000, "Kinigi", "Musanze", -1.44, 29.59,
     {"breed": "Friesian x Ankole", "sex": "female", "age": "20 months", "weight_kg": 280, "production": "4 months pregnant", "vaccinations": "FMD and LSD, September 2026", "health": "Healthy"}, None, {}),
    ("SELL", 2, "animals", "chickens", "Layer", "Layers, 20 weeks", "head", 150, 9500, "Mukamira", "Nyabihu", -1.65, 29.5,
     {"breed": "Isa Brown", "sex": "female", "age": "20 weeks", "production": "Starting to lay", "vaccinations": "Newcastle, Gumboro"}, None, {}),
    ("SELL", 8, "animals", "goats", "Doe (female)", "Local goats", "head", 6, 70000, "Gisenyi", "Rubavu", -1.702, 29.257,
     {"breed": "Local", "sex": "female", "age": "1 to 2 years", "health": "Healthy, dewormed in December"}, None, {}),
    ("SELL", 12, "materials", "machines", None, "Two-wheel tractor 12 HP", "piece", 3, 1900000, "Nyabugogo shop", "Nyarugenge", -1.94, 30.045,
     {"brand": "DemoTrac", "condition": "new", "model": "DT-12", "warranty": "1 year", "safety": "Read the manual, wear boots"}, None, {}),
    ("SELL", 12, "materials", "tools", None, "Hoes with handle", "piece", 200, 3500, "Nyabugogo shop", "Nyarugenge", -1.94, 30.045, {"brand": "Isuka (demo)", "condition": "new"}, None, {}),
    ("SELL", 12, "materials", "fertilisers", None, "NPK 17-17-17", "bag", 100, 41000, "Nyabugogo shop", "Nyarugenge", -1.94, 30.045,
     {"brand": "DemoFert", "composition": "NPK 17-17-17", "package_size": "50 kg", "safety": "Keep away from children and food", "storage": "Dry"}, None, {}),
    ("BUY", 4, "food", "vegetables", None, "Tomatoes for our kitchen", "kg", 400, 700, "Kimironko", "Gasabo", -1.95, 30.11, {"quality_grade": "Ripe, firm"}, None, {"terms": "Every Monday"}),
    ("BUY", 5, "food", "eggs", None, "Eggs", "tray", 50, 4200, "Musanze market", "Musanze", -1.499, 29.634, {}, None, {}),
    ("BUY", 2, "materials", "feed", None, "Dairy feed", "bag", 20, 15000, "Mukamira", "Nyabihu", -1.65, 29.5, {}, None, {}),
]
for i, (typ, own, cat, item, kind, title, unit, n, price, place, dist, lat, lon, det, days, extra) in enumerate(L, 1):
    cols = {"id": i, "public_id": f"L-DEMO{i:04d}", "listing_type": typ, "owner_id": own, "category": cat, "item": item, "kind": kind, "title": title, "unit": unit,
            "qty_total": n, "qty_left": n, "unit_price": price, "location_name": place, "district": dist, "latitude": lat, "longitude": lon,
            "available_from": "2026-12-21T05:00:00Z", "available_until": "2028-12-31T23:59:59Z", "created_at": NOW, **extra}
    js = q(json.dumps(det, ensure_ascii=False))
    js = f"json_set({js}, '$.expiry_date', date('now', '+{days} days'))" if days else js      # stays valid whenever the demo is loaded
    out.append(f"INSERT INTO listings ({', '.join(cols)}, details_json) VALUES ({', '.join(q(v) for v in cols.values())}, {js});")

S = [  # kind, owner, field, service, title, description, about, amount, price, unit, districts, place, languages, urgent
    ("OFFER", 10, "vet", "sick_visit", "Farm visit for sick cattle, goats and pigs", "I come to the farm, examine the animal and write the treatment and the days to wait.", "Cattle, goats, sheep, pigs", None, 15000, "visit", "Musanze|Nyabihu|Burera", None, "Kinyarwanda, English", 1),
    ("OFFER", 10, "vet", "vaccination", "Vaccination for a herd or a flock", "Price for one animal. The vaccine is paid separately.", "Cattle, chickens", None, 1000, "animal", "Musanze|Nyabihu", None, "Kinyarwanda", 0),
    ("OFFER", 11, "agronomy", "soil", "Soil test and fertiliser advice", "I take samples and explain what your field needs before planting.", "Potatoes, maize, beans", None, 20000, "sample", "Nyabihu|Musanze|Rubavu", None, "Kinyarwanda, French", 0),
    ("OFFER", 11, "agronomy", "pests", "Check of pests and diseases", "I walk through the field with you and write a plan.", "Potatoes, vegetables", None, 10000, "visit", "Nyabihu", None, "Kinyarwanda", 0),
    ("NEED", 3, "agronomy", "irrigation", "Small pump and pipes for one hectare", "I have a stream 60 metres from the field and want to water potatoes in the dry season.", "Potatoes", "1 hectare", None, "visit", "Musanze", "Kinigi", None, 0),
    ("NEED", 8, "vet", "deworming", "Deworming for 12 goats", "The goats lose weight. I need a visit this week.", "Goats", "12 animals", 25000, "visit", "Rubavu", "Gisenyi", None, 0),
]
for i, s in enumerate(S, 1):
    out.append("INSERT INTO service_listings (id, public_id, kind, owner_id, field, service, title, description, about, amount, price_rwf, price_unit, districts, location_name, "
               f"languages, urgent, created_at) VALUES ({i}, 'SV-DEMO{i:04d}', " + ", ".join(q(v) for v in (*s[:10], f"|{s[10]}|", *s[11:])) + f", '{NOW}');")
# identity, legal and professional documents (demo files are not real)
docs = [(2, "national_id", "APPROVED"), (3, "national_id", "PENDING"), (4, "company_registration", "APPROVED"), (5, "national_id", "PENDING"),
        (6, "driving_licence", "APPROVED"), (7, "national_id", "PENDING"), (8, "company_registration", "PENDING"), (9, "cooperative_certificate", "APPROVED"),
        (10, "national_id", "APPROVED"), (11, "national_id", "APPROVED"), (12, "company_registration", "APPROVED"), (10, "vet_licence", "APPROVED"), (11, "agronomy_certificate", "APPROVED")]
for i, (uid, t, st) in enumerate(docs, 1):
    out.append("INSERT INTO verification_docs (public_id, user_id, doc_type, doc_number, doc_key, stored_filename, mime_type, sha256, status, created_at) VALUES "
               f"('V-DEMO{i:04d}', {uid}, '{t}', 'DEMO-{i:04d}', 'DEMO{i:04d}', 'demo-document-not-stored', 'image/jpeg', 'demo', '{st}', '{NOW}');")
out.append(f"UPDATE users SET username='admin', staff_role='owner', password_hash={q(generate_password_hash(STAFF_PW))} WHERE id=1;")
out.append("UPDATE users SET account_kind='company' WHERE id IN (4, 8, 12);")
out.append("UPDATE users SET account_kind='cooperative' WHERE id=9;")
out.append("UPDATE users SET policy_version='1.0';")
posts = [(2, "feeling", "A good morning", "Rain came back to Nyabihu and the grass is green again. Thank you to everyone who buys our produce on time."),
         (11, "farm_tip", "Before you plant potatoes", "Use clean seed, change the field every season, and check the leaves two times a week."),
         (3, "vocabulary", "Farm words / Amagambo y'ubuhinzi", "Isuka: hoe.\nImbuto: seed.\nIfumbire: manure or fertiliser.\nUmusaruro: harvest.")]
for i, (uid, k, t, b) in enumerate(posts, 1):
    out.append(f"INSERT INTO posts (public_id, author_id, kind, title, body, created_at, updated_at) VALUES ('P-DEMO{i:04d}', {uid}, '{k}', {q(t)}, {q(b)}, '2026-12-2{i}T06:10:00Z', '2026-12-2{i}T06:10:00Z');")
out.append("COMMIT;")
(ROOT / "database" / "sample_data.sql").write_text("\n".join(out) + "\n", encoding="utf-8")
print("wrote database/sample_data.sql")
