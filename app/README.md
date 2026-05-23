# IU Analyzer — Local Prototype

UI in inglese che gira **in locale** sopra a un agente AI per il calcolo dell'**IU (Impact Unit)** a partire da transcript (`.pdf`, `.docx`, `.txt`).

```
W4H UI/
├── frontend/    Next.js 15 + TypeScript + Tailwind  (porta 3000)
└── backend/     FastAPI + Python                     (porta 8000)
```

Al momento il backend usa un **mock deterministico** che produce uno score IU coerente a partire dal testo. Quando arriva il codice del collega, lo si collega in `backend/agent_adapter.py` (vedi sotto).

---

## Prerequisiti

- Node.js ≥ 20
- Python ≥ 3.10
- npm

## Installazione (una volta sola)

Dalla cartella radice (`W4H UI/`):

```bash
npm install                                                  # root deps (concurrently)
cd frontend && npm install && cd ..                          # deps Next.js
python3 -m venv backend/.venv                                # virtualenv Python
./backend/.venv/bin/pip install -r backend/requirements.txt  # deps FastAPI
```

## Avvio (ogni volta)

Dalla radice:

```bash
npm run dev:all
```

- Frontend → http://localhost:3000
- Backend → http://localhost:8000 (docs su `/docs`)

`Ctrl+C` ferma entrambi.

---

## Come si usa

1. Apri http://localhost:3000
2. Trascina uno o più file (`.pdf` / `.docx` / `.txt`) nell'area di upload.
3. Click **Run Analysis**.
4. Vedrai:
   - lo score IU finale in alto;
   - una card per ogni parametro con il valore scelto, il peso, il pulsante **"Why this score?"** che mostra reasoning ed evidence;
   - un input numerico in ogni card.
5. Modifica un valore → premi `Enter` o esci dal campo → l'IU si ricalcola.

---

## Integrare il backend reale

Quando ricevi il codice del collega:

1. Mettilo in `backend/` (es. `backend/iu_agent/`).
2. Apri `backend/agent_adapter.py`:
   - Imposta `USE_MOCK = False`.
   - Sostituisci il blocco di esempio nella funzione `analyze(...)` con la chiamata reale, mappando gli output sul modello `Parameter` definito in `schemas.py`.
3. Aggiorna `backend/requirements.txt` se servono nuove dipendenze e rilancia `pip install -r backend/requirements.txt`.
4. La UI **non cambia**: rispetta il contratto `AnalysisResult`.

---

## Contratto API

- `POST /analyze` — multipart `files[]` → `AnalysisResult`
- `POST /recompute` — JSON `{ analysis_id, overrides: { [paramId]: value } }` → `AnalysisResult`
- `GET /health` — sanity check

Schemi completi: `backend/schemas.py`.

---

## Limiti del prototipo

- Stato in memoria: al riavvio del backend si perde l'analisi corrente.
- Single-user, niente login.
- File ≤ 20 MB ciascuno (limite client).
