#!/usr/bin/env bash
set -euo pipefail

# Unified Multi-Host SSH Deployment Orchestrator
# Pushes install_opennebula_ubuntu.sh & setup_proxmox_ceph_cluster.sh to physical nodes
# Usage:
#   ONE_HOSTS="root@10.240.10.11 root@10.240.10.12" \
#   PVE_HOSTS="root@10.240.10.21 root@10.240.10.22" \
#   ./deploy_hybrid_cloud.sh [--dry-run]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ONE_SCRIPT="${SCRIPT_DIR}/install_opennebula_ubuntu.sh"
PVE_SCRIPT="${SCRIPT_DIR}/setup_proxmox_ceph_cluster.sh"
DRY_RUN="${1:-}"

ONE_HOSTS="${ONE_HOSTS:-}"
PVE_HOSTS="${PVE_HOSTS:-}"
SSH_OPTS="-o StrictHostKeyChecking=accept-new -o ConnectTimeout=8"

if [ -z "$ONE_HOSTS" ] && [ -z "$PVE_HOSTS" ]; then
  echo "Usage: ONE_HOSTS=\"root@ip1\" PVE_HOSTS=\"root@ip2\" $0 [--dry-run]"
  echo "Scripts staged and verified:"
  ls -lh "$ONE_SCRIPT" "$PVE_SCRIPT"
  exit 0
fi

deploy_target() {
  local host="$1"
  local local_script="$2"
  local label="$3"
  local remote_path="/tmp/$(basename "$local_script")"

  echo "[$label] Target -> $host"
  if [ "$DRY_RUN" = "--dry-run" ]; then
    echo "  [DRY-RUN] scp $SSH_OPTS $local_script $host:$remote_path && ssh $SSH_OPTS $host 'chmod +x $remote_path && sudo bash $remote_path'"
    return 0
  fi

  scp $SSH_OPTS "$local_script" "${host}:${remote_path}"
  ssh $SSH_OPTS "$host" "chmod +x ${remote_path} && sudo bash ${remote_path}"
  echo "[$label] Completed -> $host"
}

for h in $ONE_HOSTS; do
  deploy_target "$h" "$ONE_SCRIPT" "OPENNEBULA-GPU"
done

for h in $PVE_HOSTS; do
  deploy_target "$h" "$PVE_SCRIPT" "PROXMOX-CEPH-HCI"
done

echo "Hybrid Cloud Multi-Host Deployment Finished."
