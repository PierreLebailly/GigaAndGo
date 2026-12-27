#!/bin/bash
# Pose la vraie signature sur l'appli. L'ancienne clé, publique, passe le relais à la nouvelle, gardée dans le secret GIGANGO_KEY :
# les mises à jour s'installent donc par-dessus, et l'ancienne clé ne suffit plus à en fabriquer une.
set -euo pipefail
in=$1; out=$2; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
[ -n "${GIGANGO_KEY:-}" ] || { echo "::error::Il manque le secret GIGANGO_KEY"; exit 1; }
printf %s "$GIGANGO_KEY" | tr -d '[:space:]' | base64 -d > "$d/new.p12"
S=$(ls -d "$ANDROID_HOME"/build-tools/*/ | sort -V | tail -1)apksigner
old=(--ks app/debug.keystore --ks-pass pass:android --ks-key-alias androiddebugkey); new=(--ks "$d/new.p12" --ks-pass pass:gigango --ks-key-alias gigango)
"$S" rotate --out "$d/relais" --old-signer "${old[@]}" --set-rollback false --new-signer "${new[@]}"
"$S" sign --out "$out" --lineage "$d/relais" "${old[@]}" --next-signer "${new[@]}" "$in"
"$S" verify --verbose --print-certs --min-sdk-version 33 "$out" | grep -E "Verified|SHA-1|v3"
