#!/bin/sh
# Makes the test certificates of this directory with openssl 3.4 or later.
# TEST KEYS ONLY: they are public, never use them for anything else.
set -e
cd "$(dirname "$0")"
work=$(mktemp -d)
subject() { echo "/O=Able test keys, never trust/CN=$1"; }
key() { # name algorithm
  case $2 in
    rsa) openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$1.key" ;;
    ec) openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$1.key" ;;
    ed25519) openssl genpkey -algorithm Ed25519 -out "$1.key" ;;
  esac
}
root() { # name
  key "$1" ec
  openssl req -x509 -new -key "$1.key" -days 36500 -subj "$(subject "$1")" \
    -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -out "$1.pem"
}
signed() { # name algorithm root extensions [validity options]
  name=$1; key "$1" "$2"; ca=$3; printf '%b' "$4" > "$work/ext"; shift 4
  openssl req -new -key "$name.key" -subj "$(subject "$name")" -out "$work/csr"
  openssl x509 -req -in "$work/csr" -CA "$ca.pem" -CAkey "$ca.key" -extfile "$work/ext" "$@" -out "$name.pem" 2>/dev/null
}
local="subjectAltName=DNS:localhost,DNS:*.able.test,IP:127.0.0.1,IP:::1\n"
root root
signed middle ec root "basicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign\n" -days 36500
signed rsa rsa root "$local" -days 36500
signed ec ec middle "$local" -days 36500
cat middle.pem >> ec.pem
signed ed25519 ed25519 root "$local" -days 36500
signed expired ec root "$local" -not_before 20200101000000Z -not_after 20210101000000Z
signed elsewhere ec root "subjectAltName=DNS:elsewhere.able.test\n" -days 36500
signed client ec root "extendedKeyUsage=clientAuth\n" -days 36500
openssl pkcs12 -export -in ec.pem -inkey ec.key -passout pass:open -out ec.p12
openssl pkey -in rsa.key -traditional -out rsa_pkcs1.key
# Vouches for itself.
key alone ec
openssl req -x509 -new -key alone.key -days 36500 -subj "$(subject alone)" -addext "subjectAltName=DNS:localhost" -out alone.pem
rm -r "$work"
rm root.key middle.key middle.pem
for file in *.key; do
  { echo "TEST KEY ONLY, made by make.sh"; cat "$file"; } > marked
  mv -f marked "$file"
done
