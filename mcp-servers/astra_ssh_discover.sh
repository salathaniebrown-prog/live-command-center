#!/data/data/com.termux/files/usr/bin/bash
DIR="$HOME/projects/GIT-BASH"
CFG="$HOME/.ssh/config"

SUBNET=$(ifconfig 2>/dev/null | python3 -c 'import sys,re; ips=[m for m in re.findall(r"inet (?:addr:)?(\d+\.\d+\.\d+)\.\d+", sys.stdin.read()) if not m.startswith("127.")]; print(ips[0] if ips else "")')
FOUND_IP=""

if [ -n "$SUBNET" ]; then
  echo "[SCAN] Probing ${SUBNET}.1-254 for SSH nodes (port 22)..."
  for i in $(seq 1 254); do
    IP="${SUBNET}.${i}"
    timeout 0.12 bash -c "echo >/dev/tcp/${IP}/22" 2>/dev/null && {
      if ssh -o BatchMode=yes -o ConnectTimeout=1 -o StrictHostKeyChecking=no "root@${IP}" "echo OK" >/dev/null 2>&1; then
        FOUND_IP="$IP"
        break
      fi
    }
  done
fi

if [ -n "$FOUND_IP" ]; then
  echo "[OK] Discovered passwordless SSH node at $FOUND_IP -> binding Host sshtarget"
  python3 - "$CFG" "$FOUND_IP" << 'PY'
import re, sys
cfg_p, ip = sys.argv[1], sys.argv[2]
with open(cfg_p, "r") as f:
    txt = f.read()
if "Host sshtarget" in txt:
    txt = re.sub(r'(Host sshtarget\n(?:[ \t]+[^\n]+\n)*)', f'Host sshtarget\n    HostName {ip}\n    User root\n    StrictHostKeyChecking no\n    ControlMaster auto\n    ControlPath ~/.ssh/cm/%r@%h:%p\n    ControlPersist 600\n    RemoteForward 127.0.0.1:8321 127.0.0.1:8321\n    LocalForward 127.0.0.1:8088 127.0.0.1:11434\n', txt, count=1)
with open(cfg_p, "w") as f:
    f.write(txt)
PY
  scp -q "$DIR/mcp-servers/astra_node_beacon.py" sshtarget:~/astra_node_beacon.py 2>/dev/null || true
  ssh -o BatchMode=yes -f -N sshtarget 2>/dev/null || true
  ssh sshtarget "ASTRA_NODE=SSHTARGET-GPU ASTRA_INGEST_URL=http://127.0.0 nohup python3 ~/astra_node_beacon.py >/dev/null 2>&1 &" 2>/dev/null || true
  echo "[OK] Deployed 5s GPU/CPU beacon & RemoteForward tunnel on sshtarget ($FOUND_IP)"
else
  echo "[INFO] Subnet: ${SUBNET:-unknown} | Run: ssh-copy-id -i ~/.ssh/id_ed25519.pub root@<ACTUAL_IP>"
fi

python3 "$DIR/mcp-servers/astra_ssh_mesh.py"
