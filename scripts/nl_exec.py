import sys, json, subprocess, urllib.request

DANGEROUS = ("rm ", "rm -", "pkill", "kill ", "dd ", "mkfs", "> /dev", "chmod -R", "shutdown", "reboot")

def main():
    query = " ".join(sys.argv[1:]).strip()
    if not query:
        print("Usage: ai <regular sentence>")
        return

    prompt = (
        "Translate this request into ONE safe Termux bash command. "
        "Output ONLY the raw command with no markdown, no backticks, and no explanation:\n" + query
    )
    payload = {
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
        "max_tokens": 120
    }

    try:
        req = urllib.request.Request(
            "http://127.0.0",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cmd = data["choices"][0]["message"]["content"].strip().strip("`")
        if cmd.startswith("bash\n"):
            cmd = cmd[5:].strip()
    except Exception as err:
        print(f"llama-server (:8085) unreachable: {err}")
        return

    print(f"EXEC -> {cmd}")
    if any(tok in cmd for tok in DANGEROUS):
        ans = input("Destructive command detected. Execute? [y/N]: ").strip().lower()
        if ans != "y":
            print("Aborted.")
            return

    subprocess.run(cmd, shell=True)

if __name__ == "__main__":
    main()
