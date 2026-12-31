#!/data/data/com.termux/files/usr/bin/sh
TS_SOCK="$TMPDIR/tailscaled.sock"
tailscale --socket="$TS_SOCK" up --accept-routes --hostname="astra-termux"
tailscale --socket="$TS_SOCK" status
