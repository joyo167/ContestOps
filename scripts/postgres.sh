#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
root="$PWD/.cache/postgres"
data="$root/data"
umask 077
mkdir -p "$root"
chmod 700 "$root"
export PGHOST="$root" PGPORT=55432 PGUSER=contestops PGDATABASE=postgres
unset PGSERVICE PGHOSTADDR PGOPTIONS
case "${1:-start}" in
  start)
    if [ ! -f "$data/PG_VERSION" ]; then
      initdb -D "$data" -U contestops --encoding=UTF8 --locale=C --auth-local=trust --auth-host=reject
      printf "\nlisten_addresses = ''\nunix_socket_directories = '%s'\nport = 55432\nshared_buffers = 32MB\nmax_connections = 20\n" "$root" >> "$data/postgresql.conf"
    fi
    pg_ctl -D "$data" status >/dev/null || pg_ctl -D "$data" -l "$root/server.log" -w start
    for name in contestops_dev contestops_test; do
      if [ "$(psql -XAtc "SELECT 1 FROM pg_database WHERE datname = '$name'")" != 1 ]; then
        createdb "$name"
      fi
    done ;;
  stop) if pg_ctl -D "$data" status >/dev/null; then pg_ctl -D "$data" -m fast -w stop; fi ;;
  *) echo "Use start or stop"; exit 1 ;;
esac
