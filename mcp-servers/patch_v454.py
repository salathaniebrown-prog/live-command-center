import os

base = os.path.expanduser("~/projects/GIT-BASH/mcp-servers")
js_path = os.path.join(base, "v454_causal_hud.js")

js_code = """(function(){
  if(document.getElementById("v454-causal-card")) return;

  var card = document.createElement("div");
  card.id = "v454-causal-card";
  card.style.cssText = "margin-top:12px;background:#081122;border:1px solid #818cf8;border-radius:6px;padding:12px;font-family:Calibri,sans-serif;color:#e0e7ff;";

  card.innerHTML = "<h2 style='color:#a5b4fc;font-size:15px;border-bottom:1px solid #312e81;padding-bottom:6px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;'>" +
                   "<span>12. BAYESIAN CAUSAL DAG + MARKOV SPECULATIVE PREFETCH + MERKLE LEDGER (:8365)</span>" +
                   "<span id='v454-merkle-badge' style='color:#4ade80;font-size:12px;'>MERKLE: VERIFYING...</span></h2>" +
                   "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;'>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div style='color:#f472b6;font-weight:bold;font-size:12px;margin-bottom:4px;'>BAYESIAN ROOT-CAUSE INFERENCE</div>" +
                   "<div id='v454-cause-list' style='font-size:12px;color:#e2e8f0;'>Computing causal posteriors...</div>" +
                   "</div>" +
                   "<div style='background:#0d1930;border:1px solid #1e293b;border-radius:4px;padding:8px;'>" +
                   "<div style='color:#38bdf8;font-weight:bold;font-size:12px;margin-bottom:4px;'>MARKOV PREFETCH &amp; CRYPTOGRAPHIC AUDIT</div>" +
                   "<div id='v454-prefetch' style='color:#fde047;font-size:12px;margin-bottom:4px;'>Next Predicted Action: --</div>" +
                   "<div id='v454-hash' style='color:#94a3b8;font-size:11px;font-family:monospace;'>Block Hash: --</div>" +
                   "</div></div>";

  document.body.appendChild(card);

  function pollCausal(){
    fetch("http://localhost:8365/api/v454/causal?focus=DC_MATRIX")
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(!d || !d.merkle_ledger) return;
        var m = d.merkle_ledger;
        var p = d.speculative_prefetch || {};
        document.getElementById("v454-merkle-badge").textContent = "BLOCK #" + m.chain_height + " [" + m.integrity + "]";
        document.getElementById("v454-prefetch").textContent = "Prefetch Next: " + p.predicted_next + " (" + p.confidence_pct + "% conf) -> " + p.cache_status;
        document.getElementById("v454-hash").textContent = "SHA-256 HEAD: " + m.head_hash;

        var hyps = d.hypotheses || Array.of();
        var html = "";
        hyps.forEach(function(h){
          var pct = Math.round((Number(h.posterior) || 0) * 100);
          html += "<div style='margin-bottom:4px;border-bottom:1px solid #1e293b;padding-bottom:3px;'>" +
                  "<div style='display:flex;justify-content:space-between;'><strong style='color:#c7d2fe;'>" + h.cause + "</strong><span style='color:#fbbf24;font-weight:bold;'>P=" + pct + "%</span></div>" +
                  "<div style='color:#94a3b8;font-size:11px;'>Effect: " + h.effect + " -> " + h.fix + "</div></div>";
        });
        document.getElementById("v454-cause-list").innerHTML = html;
      }).catch(function(){});
  }

  pollCausal();
  setInterval(pollCausal, 4000);
})();
"""

with open(js_path, "w", encoding="utf-8") as f:
    f.write(js_code)

tag = chr(60) + 'script src="v454_causal_hud.js"' + chr(62) + chr(60) + '/script' + chr(62)
cockpit = os.path.join(base, "v439_dc_db_ai_cockpit.html")
if os.path.exists(cockpit):
    htxt = open(cockpit, "r", encoding="utf-8").read()
    if "v454_causal_hud.js" not in htxt:
        htxt = htxt.replace(chr(60) + "/body" + chr(62), tag + "\n" + chr(60) + "/body" + chr(62))
        open(cockpit, "w", encoding="utf-8").write(htxt)
        print("MOUNTED v454 CAUSAL & MERKLE PANEL ON :8365 COCKPIT")
