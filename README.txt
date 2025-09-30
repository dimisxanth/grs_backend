# GeoRoadScan Backend (FastAPI)

## Endpoints
- `GET /api/health` → {"ok": true}
- `POST /api/export` → δέχεται JSON payload {width, height, format, add_watermark, layers[]}

Layer object: `{src?, x, y, w?, h?, opacity?}`  
- Αν υπάρχει `assets/<src>` το κολλάει.  
- Αν δεν υπάρχει, ζωγραφίζει placeholder — για να δουλεύει το test end-to-end.

## Τοπικά
```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
# φτιάξε .env (ή απλά export vars)
uvicorn app:app --reload
```

## Render (πρόταση)
- New Web Service → συνδέεις GitHub repo με αυτά τα αρχεία
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app:app --host 0.0.0.0 --port 10000`
- Environment (σε Render):
  - `SUPABASE_JWT_SECRET= ...`
  - `ALLOWED_ORIGINS=http://localhost:5173,https://dimisxanth.neocities.org`
- Μετά το deploy θα πάρεις URL τύπου: `https://<project>.onrender.com`.
  Βάλε το στο `BACKEND_URL` του index.html.
