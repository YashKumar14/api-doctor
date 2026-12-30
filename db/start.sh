set -eu
# The upstream entrypoint requires a password for init even with peer-only HBA.
# Use initdb directly so no password or trust authentication is ever necessary.
if [ ! -s "$PGDATA/PG_VERSION" ]; then
  initdb --auth-local=peer --auth-host=reject --encoding=UTF8
  pg_ctl -o "-c listen_addresses='' -c unix_socket_directories=/var/run/postgresql" -w start
  psql -X -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/init.sql
  pg_ctl -m fast -w stop
  touch "$PGDATA/doctor_initialized"
fi
test -f "$PGDATA/doctor_initialized"
exec postgres -c listen_addresses='' -c unix_socket_directories=/var/run/postgresql -c log_min_error_statement=panic -c log_error_verbosity=terse
