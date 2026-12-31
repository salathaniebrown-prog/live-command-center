#!/data/data/com.termux/files/usr/bin/sh
for pat in legal_brain dealership_core location_engine bi_superintelligence ooda_os_core astra_grafana astra_jstream astra_ram70 vserver_8101 mediapipe_edge_ml; do
  pkill -f "$pat" 2>/dev/null || true
done
echo "ACTIVE PYTHON PROCS:"
pgrep -fl "python3|cloudflared" | wc -l
