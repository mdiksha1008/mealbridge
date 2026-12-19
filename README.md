# MealBridge (Python + Streamlit)

Donors post leftover food. A request goes to every registered NGO or orphanage.
The first NGO to accept gets it, then marks it picked up and delivered.

## Run it
```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Mac / Linux
pip install -r requirements.txt
python seed.py                  # optional demo data (password demo123)
streamlit run app.py
```
Open the link Streamlit prints (usually http://localhost:8501).

**Always start it with `streamlit run app.py`. Running `python app.py` only prints "missing ScriptRunContext" warnings and shows nothing.**

## Build order (one file per step)
1. `requirements.txt`  libraries
2. `database.py`       SQLite tables: users, donations, requests
3. `auth.py`           sign up, login, password hashing
4. `services.py`       business logic: post, send requests, accept, decline, status, cancel
5. `dashboard.py`      Charts (Streamlit built-in, no extra library)
6. `app.py`            Streamlit pages for donors and NGOs
7. `seed.py`           optional demo data

## How the three tables work
- `users`: donors and NGOs (the `role` column)
- `donations`: the food, its status (open, accepted, picked, delivered, cancelled) and the NGO that took it
- `requests`: one row per donation per NGO (pending, accepted, declined, closed)

When a donation is posted, one `requests` row is created for every NGO.
When an NGO accepts, the donation is locked to it and every other pending request for that donation becomes `closed`.

## Ideas to extend
- Email or SMS alerts to NGOs (smtplib, Twilio)
- Latitude/longitude and a map (`st.map`), send requests only to nearby NGOs
- Auto-refresh the NGO page (`streamlit-autorefresh`)
- Admin role to verify NGOs
- Deploy on Streamlit Community Cloud (use PostgreSQL or Supabase there, since local SQLite files reset)
