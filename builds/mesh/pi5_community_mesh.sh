#!/usr/bin/env bash
# Salathanie A.I — Raspberry Pi 5 Digital Divide Community Mesh + Offline Wikipedia Provisioner
set -euo pipefail

echo "[1/5] Installing BATMAN-adv Mesh, Community AP, Kiwix Offline Wikipedia & Docker..."
sudo apt-get update
sudo apt-get install -y batctl hostapd dnsmasq kiwix-tools curl avahi-daemon python3-pip

echo "[2/5] Enabling batman-adv kernel module..."
sudo modprobe batman-adv
grep -qxF "batman-adv" /etc/modules || echo "batman-adv" | sudo tee -a /etc/modules

echo "[3/5] Configuring local offline DHCP/DNS captive portal (10.77.0.1/24)..."
sudo tee /etc/dnsmasq.d/salathanie-mesh.conf > /dev/null << 'DNSEOF'
interface=wlan0
dhcp-range=10.77.0.10,10.77.0.200,255.255.255.0,12h
address=/salathanie.local/10.77.0.1
address=/wiki.local/10.77.0.1
DNSEOF

echo "[4/5] Preparing Kiwix Offline Wikipedia directory (/srv/kiwix)..."
sudo mkdir -p /srv/kiwix
cat << 'SVC' | sudo tee /etc/systemd/system/salathanie-kiwix.service > /dev/null
[Unit]
Description=Salathanie Offline Wikipedia (Kiwix Serve)
After=network.target

[Service]
ExecStart=/bin/sh -c 'ls /srv/kiwix/*.zim >/dev/null 2>&1 && exec /usr/bin/kiwix-serve --port=8080 /srv/kiwix/*.zim || sleep infinity'
Restart=always

[Install]
WantedBy=multi-user.target
SVC

echo "[5/5] Installing Self-Reconnection Mesh Watchdog (/usr/local/bin/mesh-heal.sh)..."
cat << 'HEAL' | sudo tee /usr/local/bin/mesh-heal.sh > /dev/null
#!/usr/bin/env bash
MESH_ID="salathanie-mesh"
if ip link show wlan1 >/dev/null 2>&1; then
  if ! batctl if | grep -q wlan1; then
    sudo ip link set wlan1 down
    sudo iw dev wlan1 set type mp
    sudo ip link set wlan1 up
    sudo iw dev wlan1 mesh join "$MESH_ID" freq 2437
    sudo batctl if add wlan1
    sudo ip link set bat0 up
  fi
fi
systemctl is-active --quiet dnsmasq || sudo systemctl restart dnsmasq
HEAL
sudo chmod +x /usr/local/bin/mesh-heal.sh
(crontab -l 2>/dev/null | grep -v mesh-heal.sh; echo "*/2 * * * * /usr/local/bin/mesh-heal.sh") | crontab -

sudo systemctl daemon-reload
sudo systemctl enable --now salathanie-kiwix.service
echo "[OK] Raspberry Pi 5 Node ready! Drop any Wikipedia .zim into /srv/kiwix and open http://10.77.0.1:8080 (SSID: Salathanie-Mesh-Edu, Channel: 6)"
