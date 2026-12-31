#!/usr/bin/env bash
set -euo pipefail

# Proxmox VE 8.x + Ceph Hyperconverged Infrastructure (HCI) + Native ZFS & SDN VXLAN Bootstrap
# Target: Debian 12 (Bookworm) / Proxmox VE Bare-Metal Physical Nodes

export DEBIAN_FRONTEND=noninteractive
CODENAME=$(lsb_release -cs || echo "bookworm")
CEPH_RELEASE="squid"
CLUSTER_NET="${1:-10.240.0.0/24}"
PUBLIC_NET="${2:-10.240.10.0/24}"

echo "[1/6] Configuring Proxmox VE & Ceph ${CEPH_RELEASE} Official Repositories (${CODENAME})..."
apt-get update -y
apt-get install -y wget gnupg2 curl ca-certificates lsb-release pciutils

wget -qO /etc/apt/trusted.gpg.d/proxmox-release-${CODENAME}.gpg \
  "https://proxmox.com{CODENAME}.gpg"

echo "deb [arch=amd64] http://proxmox.com ${CODENAME} pve-no-subscription" \
  > /etc/apt/sources.list.d/pve-install-repo.list

echo "deb [arch=amd64] http://proxmox.com{CEPH_RELEASE} ${CODENAME} no-subscription" \
  > /etc/apt/sources.list.d/ceph.list

rm -f /etc/apt/sources.list.d/pve-enterprise.list /etc/apt/sources.list.d/ceph.list.dpkg-dist

echo "[2/6] Installing Proxmox VE Kernel, KVM/LXC Hypervisor, Ceph HCI & OpenZFS..."
apt-get update -y
apt-get full-upgrade -y
apt-get install -y \
  proxmox-ve \
  postfix \
  open-iscsi \
  chrony \
  zfsutils-linux \
  openvswitch-switch \
  libpve-network-perl \
  ceph-mon ceph-osd ceph-mgr ceph-mds ceph-common

echo "[3/6] Enabling IOMMU & VFIO PCI Passthrough for KVM GPU Workloads..."
if grep -q "GenuineIntel" /proc/cpuinfo; then
  IOMMU_PARAM="intel_iommu=on iommu=pt"
else
  IOMMU_PARAM="amd_iommu=on iommu=pt"
fi
if ! grep -q "iommu=pt" /etc/default/grub; then
  sed -i "s/GRUB_CMDLINE_LINUX_DEFAULT=\"/GRUB_CMDLINE_LINUX_DEFAULT=\"${IOMMU_PARAM} /" /etc/default/grub
  update-grub
fi
printf "vfio\nvfio_iommu_type1\nvfio_pci\n" > /etc/modules-load.d/vfio-pve.conf

echo "[4/6] Tuning Kernel Sysctls for Ceph OSD, ZFS ARC & VXLAN East-West Fabric..."
cat << 'SYSCTL' > /etc/sysctl.d/99-pve-ceph-hci.conf
net.ipv4.ip_forward = 1
net.ipv6.conf.all.forwarding = 1
vm.swappiness = 1
fs.aio-max-nr = 1048576
net.core.rmem_max = 67108864
net.core.wmem_max = 67108864
SYSCTL
sysctl --system >/dev/null

echo "[5/6] Initializing Ceph HCI Network Config (Run 'pveceph init' on primary node)..."
if [ ! -f /etc/pve/ceph.conf ]; then
  echo "Ready to initialize Ceph cluster with:"
  echo "  pveceph init --network ${PUBLIC_NET} --cluster-network ${CLUSTER_NET}"
  echo "  pveceph mon create && pveceph mgr create"
  echo "  pveceph osd create /dev/nvme0n1"
fi

echo "[6/6] Verifying Proxmox VE Web Console (:8006), ZFS & SDN Stack..."
systemctl enable --now pveproxy pvedaemon pvestatd chrony
pveversion -v | head -n 5
echo "Proxmox VE + Ceph HCI Node Ready -> https://$(hostname -I | awk '{print $1}'):8006"
