from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
mcp_p = base / "git_bash_mcp.py"
txt = mcp_p.read_text()

old_scp = '''    scp = subprocess.run(
        ["scp", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", str(CORPUS_OUT), f"{gpu_ssh_target}:{remote_dir}/train.jsonl"],
        capture_output=True, text=True
    )'''
new_scp = '''    subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", gpu_ssh_target, f"mkdir -p {remote_dir}"], capture_output=True)
    scp = subprocess.run(
        [
            "scp", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
            str(CORPUS_OUT),
            str(base / "elite_models_manifest.json"),
            str(base / "gpu_trainer_suite.py"),
            f"{gpu_ssh_target}:{remote_dir}/",
        ],
        capture_output=True, text=True
    )'''

if old_scp in txt:
    txt = txt.replace(old_scp, new_scp)
    txt = txt.replace("train_lora.py", "gpu_trainer_suite.py")
    mcp_p.write_text(txt)
    print("SUITE_DISPATCH_PATCHED")
