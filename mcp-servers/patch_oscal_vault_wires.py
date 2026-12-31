from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/oscal_vault_delivery.json" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/oscal_vault_delivery.json\n")

# 1. Wire POST /api/oscal_vault_mail into mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/oscal_vault_mail" not in mtxt:
    mtxt = mtxt.replace(
        "from oscal_exporter import generate_oscal_package",
        "from oscal_exporter import generate_oscal_package\nfrom oscal_vault_mailer import archive_and_email_oscal",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/gh_dispatch":',
        'if self.path == "/api/oscal_vault_mail": return self.send_raw(json.dumps(archive_and_email_oscal(req.get("to", "Salathaniebrown@gmail.com"))).encode(), "application/json")\n        if self.path == "/api/gh_dispatch":',
    )
    m3d.write_text(mtxt)

# 2. Expose archive_and_mail_oscal as an MCP tool in git_bash_mcp.py
mcp_p = base / "git_bash_mcp.py"
gtxt = mcp_p.read_text()
if "archive_and_mail_oscal" not in gtxt:
    tool = '''
@mcp.tool()
def archive_and_mail_oscal(recipient: str = "Salathaniebrown@gmail.com") -> dict:
    """Encrypt the NIST OSCAL 1.1.2 SSP/POA&M bundle with AES-256-GCM into GIT-BASH-VAULT and email a signed receipt."""
    from oscal_vault_mailer import archive_and_email_oscal
    return archive_and_email_oscal(recipient)
'''
    mcp_p.write_text(gtxt.replace('if __name__ == "__main__":', tool + '\nif __name__ == "__main__":'))

# 3. Update HUD OSCAL button to trigger encrypted vault archive + signed email receipt
js_p = base / "hud.js"
jtxt = js_p.read_text()
old_oscal_btn = """document.getElementById('oscal-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'OSCAL_GEN...';
  const r = await fetch('/api/export_oscal');
  const j = await r.json();
  const sum = j['plan-of-action-and-milestones']?.summary || {};
  document.getElementById('tp').textContent = 'NIST_OSCAL_1.1.2_SSP_POAM';
  document.getElementById('txt').value = JSON.stringify(sum, null, 2);
  st.textContent = `OSCAL_${sum.total_controls_exported || 546}`;
};"""
new_oscal_btn = """document.getElementById('oscal-go').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'OSCAL+VAULT...';
  const j = await api('/api/oscal_vault_mail', { to: 'Salathaniebrown@gmail.com' });
  document.getElementById('tp').textContent = 'OSCAL_VAULT_RECEIPT';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = j.aes256_gcm_vault?.uploaded ? 'VAULT+MAIL_OK' : 'OSCAL_VAULTED';
};"""
if old_oscal_btn in jtxt:
    js_p.write_text(jtxt.replace(old_oscal_btn, new_oscal_btn))

print("OSCAL_VAULT_AND_MAILER_WIRED_OK")
