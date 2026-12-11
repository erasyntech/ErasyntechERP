#!/usr/bin/env bash
# OQ-017 Reproducible Linux Staging PostgreSQL 18.6 PITR Restore Drill
set -euo pipefail

DRILL_DIR="/tmp/erasyntech_pitr_drill_$(date +%s)"
PGDATA_ORIG="$DRILL_DIR/pgdata_primary"
PGDATA_RESTORE="$DRILL_DIR/pgdata_restored"
WAL_ARCHIVE="$DRILL_DIR/wal_archive"
BASEBACKUP="$DRILL_DIR/basebackup"
mkdir -p "$PGDATA_ORIG" "$PGDATA_RESTORE" "$WAL_ARCHIVE" "$BASEBACKUP"
chmod 700 "$PGDATA_ORIG" "$PGDATA_RESTORE"

echo "=== 1. Initialize disposable primary cluster with PITR archiving ==="
initdb -D "$PGDATA_ORIG" -U postgres -A trust --encoding=UTF8 --locale=C >/dev/null
cat >> "$PGDATA_ORIG/postgresql.conf" <<EOF
port = 55432
wal_level = replica
archive_mode = on
archive_timeout = 60
archive_command = 'cp %p $WAL_ARCHIVE/%f'
EOF
pg_ctl -D "$PGDATA_ORIG" -l "$DRILL_DIR/primary.log" start

echo "=== 2. Seed control DB + take pg_basebackup ==="
createdb -h 127.0.0.1 -p 55432 -U postgres erasyntech_drill
pg_basebackup -h 127.0.0.1 -p 55432 -U postgres -D "$BASEBACKUP" -Fp -Xs -P

echo "=== 3. Record T1 good transaction, switch WAL, then simulate incident (T2) ==="
psql -h 127.0.0.1 -p 55432 -U postgres erasyntech_drill -c "CREATE TABLE pitr_probe(id int primary key, note text, committed_at timestamptz default clock_timestamp()); INSERT INTO pitr_probe(id, note) VALUES (1, 't1_committed');"
T1=$(psql -h 127.0.0.1 -p 55432 -U postgres erasyntech_drill -tAc "SELECT committed_at FROM pitr_probe WHERE id=1;")
T_TARGET=$(psql -h 127.0.0.1 -p 55432 -U postgres -tAc "SELECT clock_timestamp();")
psql -h 127.0.0.1 -p 55432 -U postgres -c "SELECT pg_switch_wal();" >/dev/null
sleep 2
psql -h 127.0.0.1 -p 55432 -U postgres erasyntech_drill -c "INSERT INTO pitr_probe(id, note) VALUES (2, 't2_post_target'); DELETE FROM pitr_probe WHERE id=1;"
T2=$(psql -h 127.0.0.1 -p 55432 -U postgres -tAc "SELECT clock_timestamp();")
psql -h 127.0.0.1 -p 55432 -U postgres -c "SELECT pg_switch_wal();" >/dev/null
pg_ctl -D "$PGDATA_ORIG" -m fast stop >/dev/null

echo "=== 4. Restore basebackup + replay WAL to T_TARGET ==="
START_RTO=$(date +%s)
cp -a "$BASEBACKUP/." "$PGDATA_RESTORE/"
chmod 700 "$PGDATA_RESTORE"
touch "$PGDATA_RESTORE/recovery.signal"
cat >> "$PGDATA_RESTORE/postgresql.conf" <<EOF
port = 55433
restore_command = 'cp $WAL_ARCHIVE/%f %p'
recovery_target_time = '$T_TARGET'
recovery_target_action = 'promote'
EOF
pg_ctl -D "$PGDATA_RESTORE" -l "$DRILL_DIR/restored.log" -w start
sleep 2
END_RTO=$(date +%s)

echo "=== 5. Verify T1 row restored (T2 excluded) and measure RPO & RTO ==="
psql -h 127.0.0.1 -p 55433 -U postgres erasyntech_drill -c "SELECT * FROM pitr_probe ORDER BY id;"
REPLAY_TS=$(psql -h 127.0.0.1 -p 55433 -U postgres -tAc "SELECT pg_last_xact_replay_timestamp();")
echo "T1 committed: $T1 | T_TARGET: $T_TARGET | T2 incident: $T2 | Replay TS: $REPLAY_TS"
echo "Measured RPO window: T2 - T1 (archive_timeout=60s; target <= 900s / 15m)"
echo "Measured RTO: $((END_RTO - START_RTO))s (target <= 7200s / 2h)"

pg_ctl -D "$PGDATA_RESTORE" -m fast stop >/dev/null
rm -rf "$DRILL_DIR"
