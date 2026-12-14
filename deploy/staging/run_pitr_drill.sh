#!/usr/bin/env bash
# OQ-017 Reproducible Linux Staging PostgreSQL 18.6 PITR Restore Drill
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
export PYTHONPATH="$REPO_ROOT/scripts${PYTHONPATH:+:$PYTHONPATH}"

DRILL_DIR="/tmp/erasyntech_pitr_drill_$(date +%s)"
PGDATA_ORIG="$DRILL_DIR/pgdata_primary"
PGDATA_RESTORE="$DRILL_DIR/pgdata_restored"
WAL_ARCHIVE="$DRILL_DIR/wal_archive"
BASEBACKUP="$DRILL_DIR/basebackup"
PROBE_DIR="$DRILL_DIR/probe"
ARCHIVE_WAIT_TIMEOUT_S=60
RESTORE_PROMOTE_TIMEOUT_S=60

mkdir -p "$PGDATA_ORIG" "$PGDATA_RESTORE" "$WAL_ARCHIVE" "$BASEBACKUP" "$PROBE_DIR"
chmod 700 "$PGDATA_ORIG" "$PGDATA_RESTORE"

cleanup() {
  pg_ctl -D "$PGDATA_RESTORE" -m immediate stop >/dev/null 2>&1 || true
  pg_ctl -D "$PGDATA_ORIG" -m immediate stop >/dev/null 2>&1 || true
  rm -rf "$DRILL_DIR"
}
trap cleanup EXIT

restore_probe() {
  local fname="$1"
  local dst="$PROBE_DIR/probe_${fname}"
  rm -f "$dst"
  if cp "$WAL_ARCHIVE/$fname" "$dst" 2>/dev/null && [ -s "$dst" ]; then
    return 0
  fi
  rm -f "$dst"
  return 1
}

poll_archive_file() {
  local fname="$1"
  local elapsed=0
  while [ "$elapsed" -lt "$ARCHIVE_WAIT_TIMEOUT_S" ]; do
    if restore_probe "$fname"; then
      rm -f "$PROBE_DIR/probe_${fname}"
      return 0
    fi
    sleep 1
    elapsed=$((elapsed + 1))
  done
  echo "ERROR: Timed out waiting for archived file via restore_command: $fname" >&2
  return 1
}

echo "=== 1. Initialize disposable primary cluster with track_commit_timestamp=on ==="
initdb -D "$PGDATA_ORIG" -U postgres -A trust --encoding=UTF8 --locale=C >/dev/null
cat >> "$PGDATA_ORIG/postgresql.conf" <<EOF
port = 55432
listen_addresses = '127.0.0.1'
timezone = 'UTC'
wal_level = replica
archive_mode = on
archive_timeout = 300
track_commit_timestamp = on
archive_command = 'test ! -f $WAL_ARCHIVE/%f && cp %p $WAL_ARCHIVE/%f.tmp && mv $WAL_ARCHIVE/%f.tmp $WAL_ARCHIVE/%f'
EOF
pg_ctl -D "$PGDATA_ORIG" -l "$DRILL_DIR/primary.log" start

TCT_VAL=$(psql -h 127.0.0.1 -p 55432 -U postgres -tAc "SHOW track_commit_timestamp;")
if [ "$TCT_VAL" != "on" ]; then
  echo "ERROR: Expected track_commit_timestamp=on, got '$TCT_VAL'" >&2
  exit 1
fi

echo "=== 2. Seed control DB + Level 1 pg_basebackup (-Fp -Xs) & pg_verifybackup ==="
createdb -h 127.0.0.1 -p 55432 -U postgres erasyntech_drill
pg_basebackup -h 127.0.0.1 -p 55432 -U postgres -D "$BASEBACKUP" -Fp -Xs -c fast -P
pg_verifybackup "$BASEBACKUP"

echo "=== 3. T1 commit -> T1_LSN/T1_TS -> pg_switch_wal() -> restore point -> T2 -> T2_POST_LSN ==="
psql -h 127.0.0.1 -p 55432 -U postgres erasyntech_drill -c \
  "CREATE TABLE pitr_probe(id int primary key, note text); INSERT INTO pitr_probe(id, note) VALUES (1, 't1_committed');" >/dev/null

T1_INFO=$(psql -h 127.0.0.1 -p 55432 -U postgres erasyntech_drill -tAF '|' -c \
  "SELECT pg_current_wal_lsn()::text, to_char(clock_timestamp() AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"+00:00\"'), pg_walfile_name(pg_current_wal_lsn()), to_char(pg_xact_commit_timestamp(xmin) AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"+00:00\"') FROM pitr_probe WHERE id=1;")
IFS='|' read -r T1_LSN T1_TS T1_WAL_FILE T1_COMMIT <<< "$T1_INFO"

PRE_SW=$(psql -h 127.0.0.1 -p 55432 -U postgres -tAF '|' -c "SELECT pg_current_wal_lsn()::text, pg_walfile_name(pg_current_wal_lsn());")
IFS='|' read -r LSN_BEFORE SEG_BEFORE <<< "$PRE_SW"
SWITCH_LSN=$(psql -h 127.0.0.1 -p 55432 -U postgres -tAc "SELECT pg_switch_wal()::text;")
POST_SW=$(psql -h 127.0.0.1 -p 55432 -U postgres -tAF '|' -c "SELECT pg_current_wal_lsn()::text, pg_walfile_name(pg_current_wal_lsn());")
IFS='|' read -r LSN_AFTER SEG_AFTER <<< "$POST_SW"

CONTROLDATA_OUT=$(pg_controldata -D "$BASEBACKUP")

RP_INFO=$(psql -h 127.0.0.1 -p 55432 -U postgres -tAF '|' -c \
  "SELECT pg_create_restore_point('oq017_target')::text, to_char(clock_timestamp() AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"+00:00\"');")
IFS='|' read -r T_TARGET_LSN T_TARGET_TS <<< "$RP_INFO"

psql -h 127.0.0.1 -p 55432 -U postgres erasyntech_drill -c \
  "INSERT INTO pitr_probe(id, note) VALUES (2, 't2_post_target');" >/dev/null
T2_INFO=$(psql -h 127.0.0.1 -p 55432 -U postgres erasyntech_drill -tAF '|' -c \
  "SELECT pg_current_wal_lsn()::text, to_char(pg_xact_commit_timestamp(xmin) AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"+00:00\"'), pg_walfile_name(pg_current_wal_lsn()) FROM pitr_probe WHERE id=2;")
IFS='|' read -r T2_POST_LSN T2_COMMIT T2_WAL_FILE <<< "$T2_INFO"

psql -h 127.0.0.1 -p 55432 -U postgres -c "SELECT pg_switch_wal();" >/dev/null

echo "=== 4. Level 2: Metadata, *.backup, .history ancestry & archive continuity ==="
REQUIRED_WALS=$(python3 - <<PY
import glob, os
from pathlib import Path
import oq017_pitr_drill as mod

t1_lsn = mod.parse_lsn("$T1_LSN")
t_target_lsn = mod.parse_lsn("$T_TARGET_LSN")
t2_post_lsn = mod.parse_lsn("$T2_POST_LSN")
if not (t1_lsn <= t_target_lsn < t2_post_lsn):
    raise RuntimeError(f"Watermark ordering violated: $T1_LSN <= $T_TARGET_LSN < $T2_POST_LSN")

ctrl = mod.parse_pg_controldata("""$CONTROLDATA_OUT""")
wal_seg_size = int(ctrl["wal_segment_size"])
t1_file = mod.parse_wal_segment_name("$T1_WAL_FILE", wal_seg_size)
t1_seg = mod.lsn_to_seg(t1_file.tli, t1_lsn, wal_seg_size, boundary_prev=True)
if t1_seg.tli != t1_file.tli:
    raise RuntimeError("T1_TLI mismatch")

last_req = mod.evaluate_pg_switch_wal(
    mod.parse_lsn("$LSN_BEFORE"),
    mod.parse_wal_segment_name("$SEG_BEFORE", wal_seg_size),
    mod.parse_lsn("$SWITCH_LSN"),
    mod.parse_lsn("$LSN_AFTER"),
    mod.parse_wal_segment_name("$SEG_AFTER", wal_seg_size),
    t1_seg,
    wal_seg_size,
)

basebackup = Path("$BASEBACKUP")
wal_archive = Path("$WAL_ARCHIVE")
probe_dir = Path("$PROBE_DIR")
backup_label = mod.parse_backup_label((basebackup / "backup_label").read_text(encoding="utf-8"))
manifest_ranges = mod.parse_backup_manifest(basebackup / "backup_manifest")

import time
cands = []
deadline = time.monotonic() + $ARCHIVE_WAIT_TIMEOUT_S
while time.monotonic() < deadline and not cands:
    for p in sorted(wal_archive.glob(f"{backup_label['start_wal_file']}.*.backup")):
        cands.append((p.name, p.read_text(encoding="utf-8", errors="replace")))
    if not cands:
        time.sleep(0.5)

_, backup_hist = mod.match_archived_backup_history(cands, backup_label)

def loader(tli: int):
    hp = wal_archive / f"{tli:08X}.history"
    return hp.read_text(encoding="utf-8", errors="replace") if hp.exists() else None

histories = mod.validate_timeline_ancestry(
    start_tli=backup_label["start_tli"],
    target_tli=last_req.tli,
    manifest_timelines=[r["timeline"] for r in manifest_ranges],
    checkpoint_tli=int(ctrl["checkpoint_tli"]),
    backup_from=backup_label["backup_from"],
    history_loader=loader,
)

req_wals = mod.compute_required_archive_segments(
    start_tli=backup_label["start_tli"],
    start_lsn=backup_label["start_lsn"],
    stop_tli=backup_hist["stop_tli"],
    stop_lsn=backup_hist["stop_lsn"],
    last_required_wal=last_req,
    wal_segment_size=wal_seg_size,
    histories=histories,
)
t_target_seg = mod.lsn_to_seg(t1_file.tli, t_target_lsn, wal_seg_size, boundary_prev=True)
t2_file = mod.parse_wal_segment_name("$T2_WAL_FILE", wal_seg_size)
t2_seg = mod.lsn_to_seg(t2_file.tli, t2_post_lsn, wal_seg_size, boundary_prev=True)
for extra in (t_target_seg.name, t2_seg.name):
    if extra not in req_wals:
        req_wals.append(extra)
print(" ".join(req_wals))
PY
)

for wf in $REQUIRED_WALS; do
  poll_archive_file "$wf"
done

pg_ctl -D "$PGDATA_ORIG" -m fast stop >/dev/null

echo "=== 5. Level 3: LSN-targeted PITR restore & target-reached proof ==="
START_RTO=$(python3 -c 'import time; print(time.perf_counter())')
cp -a "$BASEBACKUP/." "$PGDATA_RESTORE/"
chmod 700 "$PGDATA_RESTORE"
touch "$PGDATA_RESTORE/recovery.signal"
cat >> "$PGDATA_RESTORE/postgresql.conf" <<EOF
port = 55433
listen_addresses = '127.0.0.1'
timezone = 'UTC'
restore_command = 'cp $WAL_ARCHIVE/%f %p'
recovery_target_lsn = '$T_TARGET_LSN'
recovery_target_inclusive = on
recovery_target_action = 'promote'
EOF

pg_ctl -D "$PGDATA_RESTORE" -l "$DRILL_DIR/restored.log" start

REPLAY_LSN_BEFORE_PROMOTE=""
PROMOTED=0
ELAPSED=0
while [ "$ELAPSED" -lt "$RESTORE_PROMOTE_TIMEOUT_S" ]; do
  STATE=$(psql -h 127.0.0.1 -p 55433 -U postgres -tAF '|' -c "SELECT pg_is_in_recovery(), COALESCE(pg_last_wal_replay_lsn()::text, '');" 2>/dev/null || true)
  if [ -n "$STATE" ]; then
    IFS='|' read -r IN_REC LAST_REP <<< "$STATE"
    if [ -n "$LAST_REP" ]; then
      REPLAY_LSN_BEFORE_PROMOTE="$LAST_REP"
    fi
    if [ "$IN_REC" = "f" ]; then
      PROMOTED=1
      break
    fi
  fi
  sleep 1
  ELAPSED=$((ELAPSED + 1))
done

if [ "$PROMOTED" -ne 1 ]; then
  echo "ERROR: Restored cluster did not promote within ${RESTORE_PROMOTE_TIMEOUT_S}s" >&2
  exit 1
fi
END_RTO=$(python3 -c 'import time; print(time.perf_counter())')

T_RECOVERED=$(psql -h 127.0.0.1 -p 55433 -U postgres -tAc \
  "SELECT to_char(pg_last_xact_replay_timestamp() AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"+00:00\"');")

python3 - <<PY
from datetime import datetime
from pathlib import Path
import oq017_pitr_drill as mod

log_text = Path("$DRILL_DIR/restored.log").read_text(encoding="utf-8", errors="replace")
replay_lsn = mod.parse_lsn("$REPLAY_LSN_BEFORE_PROMOTE") if "$REPLAY_LSN_BEFORE_PROMOTE" else None
proof = mod.verify_recovery_target_reached(log_text, mod.parse_lsn("$T_TARGET_LSN"), replay_lsn)
metrics = mod.compute_drill_metrics(
    t1_commit=datetime.fromisoformat("$T1_COMMIT"),
    t_target=datetime.fromisoformat("$T_TARGET_TS"),
    t_recovered=datetime.fromisoformat("$T_RECOVERED"),
    t2_commit=datetime.fromisoformat("$T2_COMMIT"),
    start_rto=float("$START_RTO"),
    end_rto=float("$END_RTO"),
    single_writer_isolated=True,
)
print("Target proof:", proof)
print("Metrics:", metrics)
PY

echo "=== 6. Final data assertions ==="
psql -h 127.0.0.1 -p 55433 -U postgres erasyntech_drill -tAc "SELECT 1;"
ROWS=$(psql -h 127.0.0.1 -p 55433 -U postgres erasyntech_drill -tAc "SELECT id FROM pitr_probe ORDER BY id;")
if [ "$ROWS" != "1" ]; then
  echo "ERROR: Expected only id=1 after PITR, got '$ROWS'" >&2
  exit 1
fi
echo "PASS: OQ-017 Linux staging PITR drill verified."
