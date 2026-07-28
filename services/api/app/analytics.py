"""Analytics engine: utilization, idle detection, dwell time.

Dihitung berdasarkan event log dari database, BUKAN dari stream video
untuk menjamin ketahanan terhadap lag stream (offline-first architecture).
Formula sesuai dengan docs/dokumentasi_teknis.md §4.
"""
from datetime import datetime, timezone
from typing import Any

def parse_ts(ts_str: str) -> datetime:
    """Parse ISO8601 string ke datetime UTC object."""
    # Handle 'Z' suffix yang sering ada di output javascript/timestamp UTC
    ts_str = ts_str.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(ts_str)
    except ValueError:
        # Fallback in case of weird parsing errors
        return datetime.now(timezone.utc)

def calculate_utilization(events: list[dict[str, Any]], unit_id: str) -> dict[str, Any]:
    """
    Menghitung metrik utilitas satu unit berdasarkan riwayat event-nya.

    Formula:
    active_time = Total waktu terdeteksi bergerak (track_started -> track_lost)
    dwell_time = Waktu per zona (zone_entered -> zone_exited)
    """
    if not events:
        return {
            "unit_id": unit_id,
            "utilization_pct": 0.0,
            "idle_time_sec": 0.0,
            "active_time_sec": 0.0,
            "zones_dwell": {},
            "status": "offline"
        }

    # Pastikan terurut berdasarkan waktu tertua -> terbaru
    events_sorted = sorted(events, key=lambda x: x["ts"])

    active_time_sec = 0.0
    zones_dwell: dict[str, float] = {}

    current_track_start: datetime | None = None
    current_zone_start: dict[str, datetime] = {}

    last_known_status = "offline"

    for ev in events_sorted:
        ts = parse_ts(ev["ts"])
        etype = ev["event_type"]
        zid = ev.get("zone_id")

        if etype == "track_started":
            current_track_start = ts
            last_known_status = "active"

        elif etype == "track_lost":
            if current_track_start:
                diff = (ts - current_track_start).total_seconds()
                active_time_sec += max(0, diff)
                current_track_start = None
            last_known_status = "offline"

        elif etype == "zone_entered" and zid:
            current_zone_start[zid] = ts

        elif etype == "zone_exited" and zid:
            if zid in current_zone_start:
                diff = (ts - current_zone_start[zid]).total_seconds()
                zones_dwell[zid] = zones_dwell.get(zid, 0.0) + max(0, diff)
                del current_zone_start[zid]

    # Handle kasus di mana track/zona masih aktif hingga event terakhir (video belum selesai)
    # Kita anggap batas hitungannya sampai timestamp event terakhir yang terekam secara keseluruhan
    last_event_ts = parse_ts(events_sorted[-1]["ts"])

    if current_track_start:
        diff = (last_event_ts - current_track_start).total_seconds()
        active_time_sec += max(0, diff)

    for zid, zstart in current_zone_start.items():
        diff = (last_event_ts - zstart).total_seconds()
        zones_dwell[zid] = zones_dwell.get(zid, 0.0) + max(0, diff)

    # Utilization (Untuk MVP ini kita asumsikan observed_time = waktu dari event pertama hingga terakhir)
    first_event_ts = parse_ts(events_sorted[0]["ts"])
    observed_time_sec = (last_event_ts - first_event_ts).total_seconds()

    # Menghindari divide by zero
    if observed_time_sec <= 0:
        observed_time_sec = active_time_sec if active_time_sec > 0 else 1.0

    # Jika active > observed, limit max 100%
    active_time_sec = min(active_time_sec, observed_time_sec)

    idle_time_sec = max(0.0, observed_time_sec - active_time_sec)
    utilization_pct = (active_time_sec / observed_time_sec) * 100.0

    return {
        "unit_id": unit_id,
        "utilization_pct": round(utilization_pct, 1),
        "idle_time_sec": round(idle_time_sec, 1),
        "active_time_sec": round(active_time_sec, 1),
        "zones_dwell": {k: round(v, 1) for k, v in zones_dwell.items()},
        "status": last_known_status
    }
