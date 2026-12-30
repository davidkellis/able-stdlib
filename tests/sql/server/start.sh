#!/bin/bash
# start.sh [DIR]: a PostgreSQL server for tests/sql/postgres_server.test.able in
# a podman (or docker) container, reachable from this machine only. DIR keeps its
# certificates. Prints the settings the test needs.
# To end it: podman rm -f able-postgres
set -e
here=$(cd "$(dirname "$0")" && pwd)
dir=${1:-$(mktemp -d)}; mkdir -p "$dir"; dir=$(cd "$dir" && pwd)
engine=$(command -v podman || command -v docker)
if [ ! -f "$dir/server.crt" ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/CN=able test root" -keyout "$dir/root.key" -out "$dir/root.crt" 2>/dev/null
  openssl req -newkey rsa:2048 -nodes -subj "/CN=localhost" -keyout "$dir/server.key" -out "$dir/server.csr" 2>/dev/null
  echo 'subjectAltName=DNS:localhost' > "$dir/names"
  openssl x509 -req -in "$dir/server.csr" -CA "$dir/root.crt" -CAkey "$dir/root.key" -CAcreateserial -days 3650 \
    -extfile "$dir/names" -out "$dir/server.crt" 2>/dev/null
fi
cp "$here/hba.conf" "$here/init.sql" "$dir/"
"$engine" rm -f able-postgres > /dev/null 2>&1 || true
"$engine" run -d --name able-postgres -p 127.0.0.1:55432:5432 -e POSTGRES_PASSWORD=tea-test --memory 512m -v "$dir:/able:ro,Z" \
  --entrypoint bash docker.io/library/postgres:18 -c '
    install -o postgres -g postgres -m 600 /able/server.key /tmp/server.key
    cp /able/init.sql /docker-entrypoint-initdb.d/
    exec docker-entrypoint.sh postgres -c ssl=on -c ssl_cert_file=/able/server.crt -c ssl_key_file=/tmp/server.key -c hba_file=/able/hba.conf' > /dev/null
for _ in $(seq 60); do "$engine" exec able-postgres pg_isready -q -h 127.0.0.1 -U able && break; sleep 0.5; done
echo "export ABLE_TEST_POSTGRES=localhost:55432 ABLE_TEST_POSTGRES_ROOT=$dir/root.crt"
