#!/usr/bin/env python
import argparse, os
from google.cloud import storage, bigquery

PROJECT = os.environ.get("GCP_PROJECT_ID")
BUCKET = os.environ.get("GCS_BUCKET")
DATASET = os.environ.get("BQ_DATASET", "rov_demo")
TABLE = os.environ.get("BQ_TABLE", "telemetry")

SCHEMA = [
    bigquery.SchemaField("timestamp_utc","TIMESTAMP"),
    bigquery.SchemaField("rov_id","STRING"),
    bigquery.SchemaField("depth_m","FLOAT"),
    bigquery.SchemaField("heading_deg","FLOAT"),
    bigquery.SchemaField("pitch_deg","FLOAT"),
    bigquery.SchemaField("roll_deg","FLOAT"),
    bigquery.SchemaField("temp_c","FLOAT"),
    bigquery.SchemaField("salinity_psu","FLOAT"),
    bigquery.SchemaField("vib_rms","FLOAT"),
    bigquery.SchemaField("motor_current_a","FLOAT"),
    bigquery.SchemaField("leak_detected","BOOL"),
    bigquery.SchemaField("latitude","FLOAT"),
    bigquery.SchemaField("longitude","FLOAT"),
]

def ensure_dataset(bq):
    ds_ref = bigquery.Dataset(f"{PROJECT}.{DATASET}")
    ds_ref.location = "US"
    try:
        bq.get_dataset(ds_ref)
        print(f"Dataset exists: {DATASET}")
    except Exception:
        bq.create_dataset(ds_ref, exists_ok=True)
        print(f"Created dataset: {DATASET}")

def ensure_table(bq):
    table_id = f"{PROJECT}.{DATASET}.{TABLE}"
    try:
        bq.get_table(table_id)
        print(f"Table exists: {table_id}")
        return table_id
    except Exception:
        table = bigquery.Table(table_id, schema=SCHEMA)
        table.time_partitioning = bigquery.TimePartitioning(
            type_=bigquery.TimePartitioningType.DAY,
            field="timestamp_utc",
        )
        table = bq.create_table(table)
        print(f"Created table: {table.full_table_id}")
        return table_id

def upload_to_gcs(local_path, gcs_uri):
    client = storage.Client(project=PROJECT)
    if not gcs_uri.startswith("gs://"):
        raise ValueError("gcs-path must be gs://...")
    _, _, bucket_name, *blob_parts = gcs_uri.replace("gs://","").split("/")
    blob_name = "/".join(blob_parts)
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_name)
    blob.upload_from_filename(local_path)
    print(f"Uploaded to gs://{bucket_name}/{blob_name}")

def load_to_bq(bq, gcs_uri):
    table_id = f"{PROJECT}.{DATASET}.{TABLE}"
    job_config = bigquery.LoadJobConfig(
        schema=SCHEMA,
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
    )
    load_job = bq.load_table_from_uri(gcs_uri, table_id, job_config=job_config)
    print("Starting BigQuery load job...")
    load_job.result()
    print("Load complete.")
    dest = bq.get_table(table_id)
    print(f"Table now has {dest.num_rows} rows.")

def create_views(bq):
    sql_path = os.path.join(os.path.dirname(__file__), "bq.sql")
    with open(sql_path, "r") as f:
        template = f.read()
    sql = template.format(project=PROJECT, dataset=DATASET, table=TABLE)
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        bq.query(stmt).result()
    print("Views created: v_hourly_metrics, v_anomalies")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True, help="Local CSV path")
    ap.add_argument("--gcs-path", required=True, help="gs://bucket/path.csv")
    args = ap.parse_args()

    if not PROJECT or not BUCKET:
        raise SystemExit("Set env vars: GCP_PROJECT_ID, GCS_BUCKET (and optionally BQ_DATASET/BQ_TABLE)")

    bq = bigquery.Client(project=PROJECT)
    ensure_dataset(bq)
    ensure_table(bq)
    upload_to_gcs(args.csv, args.gcs_path)
    load_to_bq(bq, args.gcs_path)
    create_views(bq)
    print("Done. Connect Looker Studio to the dataset to visualize.")

if __name__ == "__main__":
    main()
