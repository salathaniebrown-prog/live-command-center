#!/usr/bin/env bash
set -euo pipefail

VM_NAME="${1:-astra-db-node-01}"
HOST_IF="${2:-eth0}"
USB_VID="${3:-0x0bda}"
USB_PID="${4:-0x8812}"

nmcli con show br0 >/dev/null 2>&1 || nmcli con add type bridge ifname br0 con-name br0 stp no
nmcli con show br0-slave >/dev/null 2>&1 || nmcli con add type bridge-slave ifname "$HOST_IF" con-name br0-slave master br0
nmcli con up br0

VBoxManage modifyvm "$VM_NAME" --nic1 bridged --bridgeadapter1 br0 --nictype1 82540EM --cableconnected1 on
VBoxManage modifyvm "$VM_NAME" --usb on --usbxhci on
VBoxManage usbfilter add 0 --target "$VM_NAME" --name "Dedicated-WiFi-USB" --vendorid "$USB_VID" --productid "$USB_PID" || true

echo "OK: br0 active, $VM_NAME bridged to $HOST_IF, USB Wi-Fi ($USB_VID:$USB_PID) attached"
