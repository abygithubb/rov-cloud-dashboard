# ROV Data → BigQuery Dashboard (GCP)

End‑to‑end sample project that simulates **ROV (Remotely Operated Vehicle)** telemetry, 
loads it into **Google Cloud (GCS + BigQuery)**, runs basic transformations/anomaly checks, 
and prepares the data for a **Looker Studio** dashboard.

> **Why this repo?** Tailored for engineers pivoting from robotics/subsea to cloud & data. 
It shows practical, minimal patterns you can talk through in interviews and extend at work.

---

## 🧭 Architecture

1. **Python generator** creates realistic ROV telemetry CSVs (`data/`).
2. **Ingestion script** uploads CSV to **GCS**, creates **BigQuery** dataset/table, and loads data.
3. **Transformations** create an **hourly aggregate** + a simple **anomaly view**.
4. You connect **Looker Studio** to the BigQuery tables to build charts (depth, temp, current, alarms).

```
Python → CSV → GCS → BigQuery (raw) → BigQuery (views) → Looker Studio
```

---

## 📦 Repo layout

```
rov-cloud-dashboard/
├─ README.md
├─ requirements.txt
├─ .gitignore
├─ LICENSE
├─ data/
│  └─ (generated CSVs land here)
└─ src/
   ├─ generate_data.py        # synthesize ROV telemetry
   ├─ ingest.py               # upload to GCS + load to BigQuery + create views
   └─ bq.sql                  # SQL templates (views, schema)
```

---

## 🚀 Quick start

### 0) Prereqs
- Python 3.10+
- Google Cloud project (billing enabled)
- BigQuery + Cloud Storage APIs enabled
- Service account with roles:
  - `Storage Object Admin` (or fine-grained equivalent for your bucket)
  - `BigQuery Admin` (or `Data Editor` + dataset-level permissions)
- Download service account JSON and set `GOOGLE_APPLICATION_CREDENTIALS`.

### 1) Clone & install
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2) Configure environment
Set the following env vars (add to your shell profile or a `.env` you load):
```bash
export GOOGLE_APPLICATION_CREDENTIALS="$HOME/keys/your-sa.json"
export GCP_PROJECT_ID="your-project-id"
export GCS_BUCKET="your-bucket-name"           # must already exist
export BQ_DATASET="rov_demo"                    # will be created if missing
export BQ_TABLE="telemetry"
```

### 3) Generate sample data
```bash
python src/generate_data.py   --rows 5000   --days 2   --rov-id ROV-72   --out data/rov_telemetry.csv
```

### 4) Ingest to GCP
Uploads the CSV to GCS, creates BigQuery dataset/table, loads data, and builds views.
```bash
python src/ingest.py   --csv data/rov_telemetry.csv   --gcs-path gs://$GCS_BUCKET/rov/rov_telemetry.csv
```

### 5) Build a quick dashboard (Looker Studio)
1. Go to **Looker Studio** → *Create* → *Data source* → **BigQuery**.
2. Choose your **Project → Dataset (`$BQ_DATASET`) → Table (`$BQ_TABLE`)** for raw, and the **views**:
   - `v_hourly_metrics`
   - `v_anomalies`
3. Suggested charts:
   - Time series: **avg depth_m** by hour (filter by `rov_id`).
   - Combo chart: **avg motor_current_a** + **anomaly_count** by hour.
   - Table: recent anomalies with fields `timestamp_utc, rov_id, reason, value`.
4. Add filters for `rov_id`, `leak_detected`, `heading_deg` buckets.

---

## 🗃️ Data model (CSV schema)

| Column | Type | Description |
|---|---|---|
| timestamp_utc | TIMESTAMP | Event timestamp (UTC) |
| rov_id | STRING | ROV identifier |
| depth_m | FLOAT | Depth in meters (positive) |
| heading_deg | FLOAT | 0–360 |
| pitch_deg | FLOAT | -180 to 180 |
| roll_deg | FLOAT | -180 to 180 |
| temp_c | FLOAT | Water temperature |
| salinity_psu | FLOAT | Practical salinity units |
| vib_rms | FLOAT | Vibration RMS |
| motor_current_a | FLOAT | Motor current |
| leak_detected | BOOL | 0/1 |
| latitude | FLOAT | Approx lat |
| longitude | FLOAT | Approx lon |

Partitioning:
- The BigQuery table is partitioned by `DATE(timestamp_utc)` (ingest script will set this).

---

## 🧪 Anomaly logic (simple & explainable)

- **Vibration spike**: `vib_rms > 2.5`
- **Motor current high**: `motor_current_a > 30`
- **Leak event**: `leak_detected = TRUE`
- These thresholds are **for demo**; tune per system.

---

## 🔐 Security & costs

- Keep raw files in a **lifecycle-managed** GCS path (e.g., move to `Nearline` after 30–90 days).
- Restrict dataset and bucket access using IAM + BQ authorized views.
- BigQuery costs are small for demo scale; use byte‑limited queries in Looker Studio.

---

## 🧰 Local development tips

- Use a `.env` file and `python-dotenv` to avoid leaking secrets.
- Never commit credentials; the `.gitignore` protects common secret paths.
- Add sample screenshots of your Looker Studio dashboard in a `docs/` folder (optional).

---

## 🗺️ Extending the project

- Add **BQML** for time-series forecasting of `motor_current_a` or `vib_rms`.
- Stream data with **Pub/Sub + Dataflow** (instead of batch CSV).
- Add a **dbt** project for versioned transformations.
- Containerize with **Docker** and run in **Cloud Run**.

---

## 📝 License
MIT — see [LICENSE](LICENSE).
