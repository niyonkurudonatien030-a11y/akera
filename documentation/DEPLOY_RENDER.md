# Put Akera online (GitHub + Render)

Akera is a new app: use a **new** GitHub repository and a **new** Render service. Do not put it over AmataShield.

1. On github.com press **+ > New repository**, name it `akera`, leave everything else empty, press **Create**.
2. Push this folder to it (branch `main`).
3. On dashboard.render.com press **New > Blueprint**, choose the `akera` repository. Render reads `render.yaml`.
4. Render asks for the values marked "sync: false". Fill only these two and leave the others empty:
   - `STAFF_OWNER_USERNAME`: the name you want for the staff page
   - `STAFF_OWNER_PASSWORD`: 12+ characters with a-z, A-Z, 0-9 and a symbol
5. Wait for **Live**, then open `/api/health`: it must show `"version": "1.0.0"`.
6. Open `/staff.html` and sign in. Approve licences and ID documents in **Console > Documents**.

## Good to know
- **Free plan**: storage is temporary. Accounts, deals and photos are erased at every deploy or restart. For real users take a paid instance with a disk and set `DATA_DIR=/var/data` and `STORAGE_PERSISTENT=1` (lines at the end of `render.yaml`).
- **Demo people**: `DEMO_DATA=1` fills an empty database with fictional people and goods (password `Demo1234!`, for example 0788000002). Everybody can read that password, so set `DEMO_DATA=0` before real users come.
- **Email**: set `BREVO_API_KEY` and `MAIL_FROM` for automatic email on the free plan.
- **Android app**: see `ANDROID_APK.md`. Akera needs its own package and its own signing key.
