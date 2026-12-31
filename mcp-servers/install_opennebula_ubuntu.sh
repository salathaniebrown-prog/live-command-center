#!/usr/bin/env bash
set -euo pipefail

# OpenNebula 6.10 LTS Cloud Installation for Ubuntu 22.04 (Jammy) / 24.04 (Noble)
# Includes: Official Repos & GPG Keys, NVIDIA GPU/KVM Drivers, Core Daemons, OneGate, OneFlow & Sunstone

export DEBIAN_FRONTEND=noninteractive
UBUNTU_CODENAME=$(lsb_release -cs)
ONE_VERSION="6.10"

echo "[1/6] Adding OpenNebula & NVIDIA CUDA Official GPG Keys and Repositories (${UBUNTU_CODENAME})..."
sudo apt-get update -y
sudo apt-get install -y wget gnupg2 apt-transport-https ca-certificates curl software-properties-common lsb-release

sudo mkdir -p /etc/apt/keyrings
wget -q -O- https://opennebula.io | sudo gpg --dearmor --yes -o /etc/apt/keyrings/opennebula.gpg
echo "deb [signed-by=/etc/apt/keyrings/opennebula.gpg] https://opennebula.io{ONE_VERSION}/Ubuntu/${UBUNTU_CODENAME} stable opennebula" | \
  sudo tee /etc/apt/sources.list.d/opennebula.list

# Official NVIDIA CUDA / GPU Repository for PCI Passthrough & AI Compute Nodes
if ! dpkg -l | grep -q cuda-keyring; then
  DISTRO_VER=$(lsb_release -rs | tr -d '.')
  wget -q "https://nvidia.com{DISTRO_VER}/x86_64/cuda-keyring_1.1-1_all.deb" -O /tmp/cuda-keyring.deb
  sudo dpkg -i /tmp/cuda-keyring.deb && rm -f /tmp/cuda-keyring.deb
fi

echo "[2/6] Installing OpenNebula Core Daemons, OneGate, OneFlow, Sunstone & KVM/GPU Packages..."
sudo apt-get update -y
sudo apt-get install -y \
  opennebula \
  opennebula-sunstone \
  opennebula-gate \
  opennebula-flow \
  opennebula-tools \
  opennebula-node-kvm \
  qemu-kvm libvirt-daemon-system bridge-utils pciutils

echo "[3/6] Enabling IOMMU & VFIO PCI Passthrough for Datacenter GPUs..."
if grep -q "GenuineIntel" /proc/cpuinfo; then
  IOMMU_PARAM="intel_iommu=on iommu=pt"
else
  IOMMU_PARAM="amd_iommu=on iommu=pt"
fi
if ! grep -q "iommu=pt" /etc/default/grub; then
  sudo sed -i "s/GRUB_CMDLINE_LINUX_DEFAULT=\"/GRUB_CMDLINE_LINUX_DEFAULT=\"${IOMMU_PARAM} /" /etc/default/grub
  sudo update-grub
fi
printf "vfio\nvfio_iommu_type1\nvfio_pci\n" | sudo tee /etc/modules-load.d/vfio-gpu.conf >/dev/null

echo "[4/6] Configuring Sunstone, OneGate & OneFlow Endpoints..."
# Bind Sunstone to 0.0.0.0:9869 for LAN / VPN / Cloudflare Tunnel access
sudo sed -i 's/:host: 127.0.0.1/:host: 0.0.0.0/' /etc/one/sunstone-server.conf
sudo sed -i 's/:host: 127.0.0.1/:host: 0.0.0.0/' /etc/one/onegate-server.conf
sudo sed -i 's/:host: 127.0.0.1/:host: 0.0.0.0/' /etc/one/oneflow-server.conf

echo "[5/6] Initializing OpenNebula Credentials & Starting Core Daemons..."
if [ ! -f /var/lib/one/.one/one_auth ]; then
  sudo -u oneadmin mkdir -p /var/lib/one/.one
  echo "oneadmin:$(openssl rand -hex 12)" | sudo tee /var/lib/one/.one/one_auth >/dev/null
  sudo chmod 600 /var/lib/one/.one/one_auth
fi

sudo systemctl daemon-reload
sudo systemctl enable --now opennebula opennebula-scheduler
sudo systemctl enable --now opennebula-sunstone opennebula-gate opennebula-flow libvirtd

echo "[6/6] Verifying OpenNebula Daemons & Sunstone Dashboard..."
sleep 2
sudo -u oneadmin oneuser show 0
ss -tulpn | grep -E "2633|9869|5030|2474" || true
echo "OpenNebula Sunstone Dashboard ready at http://$(hostname -I | awk '{print $1}'):9869"
