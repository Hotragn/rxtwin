#!/usr/bin/env bash
# Install one exact Relate release with the three checks from the official pinned-install steps
# (context/relate_docs/get-started.txt, "Install a pinned relate"): the signature on SHA256SUMS against the
# release key pinned in install.sh, the signed first line naming the release, and the binary's SHA-256.
# If any check fails, nothing is installed.
# Skips the download when `relate --version` already prints the pinned version.
# Usage: bash scripts/install-relate.sh [install dir]   (default ~/.local/bin). Needs curl and ssh-keygen.
# make relate runs it.
set -euo pipefail
VERSION="${RELATE_VERSION:-v1.6.0}"
DEST="${1:-$HOME/.local/bin}"
for have in "$DEST/relate" "$(command -v relate 2>/dev/null || true)"; do
  [ -n "$have" ] && [ -x "$have" ] || continue
  # capture first: relate panics on a closed pipe (grep -q), which pipefail would turn into a false "no"
  got="$("$have" --version 2>/dev/null || true)"
  if printf '%s\n' "$got" | grep -qx "Relate $VERSION"; then
    echo "Relate $VERSION is already installed at $have; nothing to do."
    exit 0
  fi
done
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64)  ASSET=relate-linux-amd64 ;;
  Linux-aarch64|Linux-arm64) ASSET=relate-linux-arm64 ;;
  Darwin-arm64)  ASSET=relate-darwin-arm64 ;;
  Darwin-x86_64) ASSET=relate-darwin-amd64 ;;
  *) echo "install_relate: no Relate build for $(uname -s) $(uname -m)" >&2; exit 1 ;;
esac
BASE="https://github.com/relatedb/relate/releases/download/$VERSION"
WORK="$(mktemp -d)"
trap 'rm -f "$WORK"/*; rmdir "$WORK"' EXIT
cd "$WORK"
curl -sSfLO "$BASE/$ASSET"
curl -sSfLO "$BASE/SHA256SUMS"
curl -sSfLO "$BASE/SHA256SUMS.sig"
echo 'relate-release ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIHgv/GHY5mtv/HopH/J/T7KrTT7eOVFEG2ueT4iRKwbK relate-release' > allowed_signers
ssh-keygen -Y verify -f allowed_signers -I relate-release -n relate-release -s SHA256SUMS.sig < SHA256SUMS
[ "$(head -n 1 SHA256SUMS)" = "# relate-release-version: $VERSION" ] || { echo "install_relate: SHA256SUMS is not for $VERSION" >&2; exit 1; }
if command -v sha256sum >/dev/null; then grep "  $ASSET\$" SHA256SUMS | sha256sum -c -; else grep "  $ASSET\$" SHA256SUMS | shasum -a 256 -c -; fi
mkdir -p "$DEST"
install -m 0755 "$ASSET" "$DEST/relate"
"$DEST/relate" --version > "$WORK/version.txt"; head -n 1 "$WORK/version.txt"
