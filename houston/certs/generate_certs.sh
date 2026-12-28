#!/bin/bash
# Generate a small CA + server + role-specific client certificates for mTLS.
#
# Roles are encoded in the client certificate OU and are interpreted only by
# the trusted local TLS gateway:
#   OU=kid      -> drawing tablet, may upload planets
#   OU=manager  -> manager tablet, may inspect/delete/clear
#
# Usage:
#   SERVER_IP=192.168.0.52 ./generate_certs.sh
#   SERVER_IP=192.168.0.52 CLIENT_P12_PASSWORD=<secret> ./generate_certs.sh
#   SERVER_IP=192.168.0.52 MANAGER_P12_PASSWORD=<secret> ./generate_certs.sh
#
# SERVER_IP is required. This lab script does not guess a hotspot address.
# If CLIENT_P12_PASSWORD is unset, a random password is written to p12-password.
#
# Output includes:
#   ca.crt / ca.key
#   server.crt / server.key
#   client.crt / client.key / client.p12      (kid role; legacy names retained)
#   manager.crt / manager.key / manager.p12   (manager role)

set -euo pipefail
umask 077
cd "$(dirname "$0")"

DAYS="${DAYS:-825}"
SERVER_DNS="${SERVER_DNS:-kids-galaxy.local}"

if [[ -z "${SERVER_IP:-}" ]]; then
  echo "Set SERVER_IP to this computer's LAN address." >&2
  echo "Example: SERVER_IP=192.168.0.52 ./generate_certs.sh" >&2
  exit 1
fi

if [[ -z "${CLIENT_P12_PASSWORD:-}" ]]; then
  CLIENT_P12_PASSWORD="$(openssl rand -hex 16)"
fi
MANAGER_P12_PASSWORD="${MANAGER_P12_PASSWORD:-$CLIENT_P12_PASSWORD}"
printf '%s\n' "$CLIENT_P12_PASSWORD" > p12-password
chmod 600 p12-password

SUBJ_CA="/CN=KidsGalaxy-CA"
SUBJ_SERVER="/CN=${SERVER_DNS}"
SUBJ_KID="/O=Kids Galaxy/OU=kid/CN=kids-galaxy-tablet"
SUBJ_MANAGER="/O=Kids Galaxy/OU=manager/CN=kids-galaxy-manager"

echo "=== Generating Kids Galaxy mTLS certificates ==="
echo "    server IP  : ${SERVER_IP}"
echo "    server DNS : ${SERVER_DNS}"
echo "    validity   : ${DAYS} days"
echo ""

openssl genrsa -out ca.key 4096
chmod 600 ca.key
openssl req -x509 -new -nodes -key ca.key -sha256 -days "$DAYS" \
  -out ca.crt -subj "$SUBJ_CA" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign" \
  -addext "subjectKeyIdentifier=hash"
chmod 644 ca.crt

# Enrollment intermediate: pathlen 0, clientAuth only. The API never sees ca.key.
openssl genrsa -out enrollment-ca.key 4096
chmod 600 enrollment-ca.key
openssl req -new -key enrollment-ca.key -out enrollment-ca.csr \
  -subj "/CN=KidsGalaxy-Enrollment-CA"
openssl x509 -req -in enrollment-ca.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -out enrollment-ca.crt -days "$DAYS" -sha256 \
  -extfile <(
    cat <<EOF
basicConstraints=critical,CA:TRUE,pathlen:0
keyUsage=critical,keyCertSign,cRLSign
extendedKeyUsage=clientAuth
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid,issuer
EOF
  )
chmod 644 enrollment-ca.crt
rm -f enrollment-ca.csr

enroll_db="$(mktemp -d)"
: > "${enroll_db}/index.txt"
echo 'unique_subject = no' > "${enroll_db}/index.txt.attr"
echo 1000 > "${enroll_db}/serial"
echo 1000 > "${enroll_db}/crlnumber"
cat > "${enroll_db}/openssl.cnf" <<EOF
[ ca ]
default_ca = enrollment_ca
[ enrollment_ca ]
dir               = ${enroll_db}
database          = \$dir/index.txt
new_certs_dir     = \$dir
certificate       = ${PWD}/enrollment-ca.crt
private_key       = ${PWD}/enrollment-ca.key
serial            = \$dir/serial
crlnumber         = \$dir/crlnumber
default_crl_days  = ${DAYS}
default_md        = sha256
policy            = enrollment_policy
unique_subject    = no
[ enrollment_policy ]
commonName = supplied
EOF
openssl ca -batch -config "${enroll_db}/openssl.cnf" -gencrl -out enrollment-ca.crl >/dev/null
rm -rf "${enroll_db}"
chmod 644 enrollment-ca.crl

openssl genrsa -out server.key 2048
chmod 600 server.key
openssl req -new -key server.key -out server.csr -subj "$SUBJ_SERVER"
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -out server.crt -days "$DAYS" -sha256 \
  -extfile <(
    cat <<EOF
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=IP:${SERVER_IP},DNS:${SERVER_DNS},DNS:galaxy.local,DNS:localhost,IP:127.0.0.1
EOF
  )
chmod 644 server.crt
cat server.crt ca.crt > server-fullchain.crt
chmod 644 server-fullchain.crt

issue_client() {
  local prefix="$1"
  local subject="$2"
  local password_file="$3"

  openssl genrsa -out "${prefix}.key" 2048
  chmod 600 "${prefix}.key"
  openssl req -new -key "${prefix}.key" -out "${prefix}.csr" -subj "$subject"
  openssl x509 -req -in "${prefix}.csr" -CA ca.crt -CAkey ca.key -CAcreateserial \
    -out "${prefix}.crt" -days "$DAYS" -sha256 \
    -extfile <(
      cat <<EOF
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=clientAuth
EOF
    )
  chmod 644 "${prefix}.crt"
  openssl pkcs12 -export -out "${prefix}.p12" \
    -inkey "${prefix}.key" -in "${prefix}.crt" -certfile ca.crt \
    -passout "file:${password_file}"
  chmod 600 "${prefix}.p12"
}

kid_password_file="$(mktemp)"
manager_password_file="$(mktemp)"
trap 'rm -f "$kid_password_file" "$manager_password_file"' EXIT
printf '%s\n' "$CLIENT_P12_PASSWORD" > "$kid_password_file"
printf '%s\n' "$MANAGER_P12_PASSWORD" > "$manager_password_file"
chmod 600 "$kid_password_file" "$manager_password_file"

# Keep `client.*` for compatibility with the drawing app and existing installs.
issue_client "client" "$SUBJ_KID" "$kid_password_file"
issue_client "manager" "$SUBJ_MANAGER" "$manager_password_file"

rm -f ./*.csr ./ca.srl

# An empty cancel list lets the tablet door start. This lab script replaces the
# room card on every run, so it does not keep a per-tablet cancel database.
# Room setup uses scripts/production_certs.sh, which can cancel one lost tablet.
crl_db="$(mktemp -d)"
: > "${crl_db}/index.txt"
echo 'unique_subject = no' > "${crl_db}/index.txt.attr"
echo 1000 > "${crl_db}/serial"
echo 1000 > "${crl_db}/crlnumber"
cat > "${crl_db}/openssl.cnf" <<EOF
[ ca ]
default_ca = room_ca
[ room_ca ]
dir               = ${crl_db}
database          = \$dir/index.txt
new_certs_dir     = \$dir
certificate       = ${PWD}/ca.crt
private_key       = ${PWD}/ca.key
serial            = \$dir/serial
crlnumber         = \$dir/crlnumber
default_crl_days  = ${DAYS}
default_md        = sha256
policy            = room_policy
[ room_policy ]
commonName = supplied
EOF
openssl ca -batch -config "${crl_db}/openssl.cnf" -gencrl -out ca-root.crl >/dev/null
rm -rf "${crl_db}"
chmod 644 ca-root.crl
cat ca-root.crl enrollment-ca.crl > ca.crl
chmod 644 ca.crl

echo ""
echo "Certificates generated in $(pwd):"
echo "  ca.crt / ca.key                - Certificate Authority"
echo "  enrollment-ca.crt / .key       - Enrollment intermediate (client cards)"
echo "  server.crt / server.key        - TLS gateway certificate"
echo "  client.crt / client.p12        - Drawing tablet (OU=kid)"
echo "  manager.crt / manager.p12      - Manager tablet (OU=manager)"
echo "  p12-password                   - Install password (mode 0600)"
echo ""
echo "Server certificate SANs:"
openssl x509 -in server.crt -noout -ext subjectAltName | sed 's/^/  /'
echo ""
echo "Client roles:"
openssl x509 -in client.crt -noout -subject | sed 's/^/  /'
openssl x509 -in manager.crt -noout -subject | sed 's/^/  /'
echo ""
echo "Copy credentials into Android assets before release builds:"
echo "  mkdir -p ../../android/app/src/main/assets"
echo "  cp client.p12 ca.crt ../../android/app/src/main/assets/"
echo "  mkdir -p ../../android/manager/src/main/assets"
echo "  cp manager.p12 ca.crt ../../android/manager/src/main/assets/"
echo ""
echo "The install password is in p12-password. Do not print it or email it."
echo "Run the field deployment behind the mTLS gateway, not uvicorn TLS directly."
echo "For a real room, use scripts/production_certs.sh so one lost tablet can be cancelled."
