-- BigQuery SQL templates used by src/ingest.py
-- Dataset and table are parameterized in Python.

-- View: hourly aggregates
CREATE OR REPLACE VIEW `{project}.{dataset}.v_hourly_metrics` AS
SELECT
  TIMESTAMP_TRUNC(timestamp_utc, HOUR) AS hour_utc,
  rov_id,
  AVG(depth_m) AS avg_depth_m,
  AVG(temp_c) AS avg_temp_c,
  AVG(motor_current_a) AS avg_motor_current_a,
  AVG(vib_rms) AS avg_vib_rms,
  SUM(CAST(leak_detected AS INT64)) AS leak_events
FROM `{project}.{dataset}.{table}`
GROUP BY hour_utc, rov_id
ORDER BY hour_utc DESC;

-- View: simple anomalies
CREATE OR REPLACE VIEW `{project}.{dataset}.v_anomalies` AS
SELECT
  timestamp_utc,
  rov_id,
  'VIBRATION_SPIKE' AS reason,
  vib_rms AS value
FROM `{project}.{dataset}.{table}`
WHERE vib_rms > 2.5
UNION ALL
SELECT
  timestamp_utc,
  rov_id,
  'CURRENT_HIGH' AS reason,
  motor_current_a AS value
FROM `{project}.{dataset}.{table}`
WHERE motor_current_a > 30
UNION ALL
SELECT
  timestamp_utc,
  rov_id,
  'LEAK_DETECTED' AS reason,
  1 AS value
FROM `{project}.{dataset}.{table}`
WHERE leak_detected = TRUE
ORDER BY timestamp_utc DESC;
