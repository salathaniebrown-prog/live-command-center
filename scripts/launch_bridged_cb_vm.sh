#!/usr/bin/env bash
set -euo pipefail

VM_NAME="astra-coinbase-worker"
VM_DIR="${HOME}/vm_images"
DISK_IMG="${VM_DIR}/${VM_NAME}.qcow2"
ISO_PATH="${1:-${VM_DIR}/alpine-virt.iso}"
RAM_MB="${VM_RAM_MB:-2048}"
CPUS="${VM_CPUS:-2}"
BRIDGE_IF="${VM_BRIDGE_IF:-br0}"
HOST_API_PORT="8355"
GUEST_SSH_FWD="2222"
GUEST_BOT_FWD="8390"

mkdir -p "${VM_DIR}"

if ! command -v qemu-system-x86_64 >/dev/null 2>&1; then
  echo "[!] qemu-system-x86_64 not installed."
  echo "    Termux: pkg install qemu-system-x86-64-headless qemu-utils"
  echo "    Debian/Ubuntu: sudo apt install -y qemu-system-x86 qemu-utils bridge-utils"
  exit 1
fi

if [ ! -f "${DISK_IMG}" ]; then
  echo "[*] Creating 12G sparse QCOW2 disk at ${DISK_IMG}..."
  qemu-img create -f qcow2 "${DISK_IMG}" 12G
fi

ACCEL_ARGS="-accel tcg,thread=multi"
if [ -w /dev/kvm ]; then
  ACCEL_ARGS="-enable-kvm -cpu host"
fi

if [ -d "/sys/class/net/${BRIDGE_IF}" ] && [ "$(id -u)" -eq 0 ]; then
  NET_ARGS="-netdev bridge,id=net0,br=${BRIDGE_IF} -device virtio-net-pci,netdev=net0,mac=52:54:00:cb:83:55"
  echo "[*] Mode: Layer-2 Linux Bridge (${BRIDGE_IF}) -> Guest reaches Host LAN IP:${HOST_API_PORT}"
else
  NET_ARGS="-netdev user,id=net0,hostfwd=tcp:127.0.0.1:${GUEST_SSH_FWD}-:22,hostfwd=tcp:127.0.0.1:${GUEST_BOT_FWD}-:${GUEST_BOT_FWD} -device virtio-net-pci,netdev=net0"
  echo "[*] Mode: Rootless User-Net Isolation"
  echo "    - Inside Guest VM, reach Host Port ${HOST_API_PORT} at: http://10.0.2.2:${HOST_API_PORT}/api/coinbase/bot/status"
  echo "    - Host -> Guest SSH forwarded on: 127.0.0.1:${GUEST_SSH_FWD} | Bot RPC: 127.0.0.1:${GUEST_BOT_FWD}"
fi

CDROM_ARGS=""
if [ -f "${ISO_PATH}" ]; then
  CDROM_ARGS="-cdrom ${ISO_PATH} -boot d"
  echo "[*] Booting installer ISO: ${ISO_PATH}"
fi

echo "[*] Launching ${VM_NAME} (${CPUS} vCPU, ${RAM_MB}MB RAM)..."
exec qemu-system-x86_64 \
  -name "${VM_NAME}" \
  ${ACCEL_ARGS} \
  -smp "${CPUS}" \
  -m "${RAM_MB}" \
  -drive "file=${DISK_IMG},format=qcow2,if=virtio,cache=writeback" \
  ${NET_ARGS} \
  ${CDROM_ARGS} \
  -nographic
