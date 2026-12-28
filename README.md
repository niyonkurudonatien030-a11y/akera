# Akera

A mobile-first web app for farming in Rwanda. It has two modes, switched at the top of the screen.

**Market**: buy or sell

| Category | What is in it |
|---|---|
| Food products | 19 kinds: milk, vegetables, flowers, grains, eggs, honey, drinks, bread... each marked to eat or to drink, and raw, processed or perishable |
| Animals | 20 kinds, each with its own categories (cattle: dairy cow, cow, heifer, bull, ox, calf, herd) |
| Farm materials | tools, machines, irrigation, packaging, fertilisers, manure, pesticides, seeds, feed, veterinary medicines |

Every listing carries its label: brand name or alternative label, approved standard mark and its ID number, quantity and quality of one package or unit, ingredients, and safety.

**Services**: look for, or offer, veterinary and agronomy work. The professional sends a price, the client accepts, the work is recorded (with the days to wait before selling milk, meat or harvest), payment is reported and confirmed, and both sides rate each other.

> Akera holds no money and does not certify goods, animals or work. What is on a label was written by the seller.

## Rules built in
- An approved standard mark needs its ID number. Processed food needs ingredients and an expiry date. Expired goods disappear from the market and cannot be booked.
- Selling pesticides or veterinary medicines, and offering veterinary services, needs a licence that staff approved. If staff withdraw it, the vet offers disappear.
- Animals: a reminder to get the movement permit 48 hours before transport, a place to store it, and a warning on the deal while it is missing.
- Animals and packed goods are counted in whole numbers.
- At pickup and on arrival somebody takes a photo and says whether the goods match. If not, the buyer decides. Milk also has the lactometer reading.
- Visitors see no names, phone numbers or exact places.

Also included: 3-minute booking time, drivers and wages, handover code, deal chat, disputes, analytics, alerts per product, blocking, reports and appeals, staff console, English and Kinyarwanda, light and night theme, PDF and PNG export, installable on a phone.

## Run it
    pip install -r requirements.txt
    python scripts/init_db.py --sample     # optional demo people and goods
    python scripts/seed_demo.py            # optional demo deals
    python run.py                          # http://127.0.0.1:8000
    python -m pytest -q tests

Render: see `documentation/DEPLOY_RENDER.md`. On the free plan the database and photos are erased at every deploy or restart.

## Where things are
- `backend/services/catalog.py`: products, units and label fields. Add a product here and the form, filters and checks follow.
- `backend/services/services.py`: veterinary and agronomy services and bookings.
- `frontend/js/market.js`, `frontend/js/services.js`: the two modes.
- `documentation/translations_rw.csv`: all Kinyarwanda words, for a fluent speaker to correct.

Akera began as a copy of the AmataShield milk app by the same author. The two are separate apps.

## Help and Kinyarwanda

- Every page has a **Help** button. It answers from `frontend/js/help-data.json`, also while Bwiyando AI sleeps. Harder questions go to Bwiyando AI at https://bwiyandai.onrender.com (written in the HTML pages as `data-ai`, and in `backend/app.py` in the security policy).
  Only the question is sent: no name, no account. "Contact the help desk" opens the page where a person answers.
- Red messages, error pages and the sign-in page have their own help buttons.
- `frontend/js/i18n.js` has about 400 more texts, with the messages of the server. The legal page keeps its Kinyarwanda summary, because it promises a full version only after a lawyer has read it.
