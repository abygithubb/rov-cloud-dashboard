#!/usr/bin/env python
import argparse, random, csv, math
from datetime import datetime, timedelta, timezone
random.seed(72)

def clamp(x, lo, hi): return max(lo, min(hi, x))

def synth_point(ts, rov_id, lat0=47.0, lon0=-52.0, i=0):
    depth = clamp(100 + 30*math.sin(i/30.0) + random.gauss(0, 2), 5, 300)
    heading = (i * 3 + random.uniform(-5,5)) % 360
    pitch = clamp(random.gauss(0, 2), -15, 15)
    roll = clamp(random.gauss(0, 2), -15, 15)
    temp = clamp(2.0 + random.gauss(0, 0.3), -2, 10)
    sal = clamp(34 + random.gauss(0, 0.2), 30, 40)
    vib = clamp(abs(random.gauss(1.0, 0.4)), 0.2, 4.0)
    current = clamp(18 + 6*(depth/300.0) + random.gauss(0, 1.5), 5, 45)
    leak = 1 if random.random() < 0.002 else 0
    if random.random() < 0.01:
        vib = clamp(vib + random.uniform(1.0, 2.2), 0.2, 5.0)
    if random.random() < 0.01:
        current = clamp(current + random.uniform(5, 10), 5, 50)
    lat = lat0 + random.uniform(-0.02, 0.02)
    lon = lon0 + random.uniform(-0.02, 0.02)
    return {
        "timestamp_utc": ts.isoformat().replace("+00:00","Z"),
        "rov_id": rov_id,
        "depth_m": round(depth, 2),
        "heading_deg": round(heading, 1),
        "pitch_deg": round(pitch, 2),
        "roll_deg": round(roll, 2),
        "temp_c": round(temp, 2),
        "salinity_psu": round(sal, 2),
        "vib_rms": round(vib, 3),
        "motor_current_a": round(current, 2),
        "leak_detected": leak,
        "latitude": round(lat, 6),
        "longitude": round(lon, 6),
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=5000)
    ap.add_argument("--days", type=int, default=2, help="span of days back from now")
    ap.add_argument("--rov-id", type=str, default="ROV-72")
    ap.add_argument("--out", type=str, default="data/rov_telemetry.csv")
    args = ap.parse_args()
    start = datetime.now(timezone.utc) - timedelta(days=args.days)
    step = timedelta(seconds=max(1, int(args.days*86400/args.rows)))
    t = start
    with open(args.out, "w", newline="") as f:
        fieldnames = ["timestamp_utc","rov_id","depth_m","heading_deg","pitch_deg","roll_deg",
                      "temp_c","salinity_psu","vib_rms","motor_current_a","leak_detected",
                      "latitude","longitude"]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for i in range(args.rows):
            w.writerow(synth_point(t, args.rov_id, i=i))
            t += step
    print(f"Wrote {args.rows} rows to {args.out}")

if __name__ == "__main__":
    main()
