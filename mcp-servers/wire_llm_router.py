from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"
gi = Path.home() / "projects/GIT-BASH/.gitignore"
if "mcp-servers/.env.llm" not in gi.read_text():
    with gi.open("a") as f:
        f.write("mcp-servers/.env.llm\n")

mcp_p = base / "git_bash_mcp.py"
txt = mcp_p.read_text()
if "ask_tri_model_council" not in txt:
    tool_code = '''
@mcp.tool()
def ask_tri_model_council(prompt: str, email_to_gmail: bool = False) -> dict:
    """Query Qwen 2.5 7B, Llama 3.1 8B, and DeepSeek-R1-Distill in parallel with Ed25519 signing and optional Gmail delivery."""
    from llm_router import run_tri_model_council
    return run_tri_model_council(prompt, email_receipt=email_to_gmail)
'''
    mcp_p.write_text(txt.replace('if __name__ == "__main__":', tool_code + '\nif __name__ == "__main__":'))
    print("LLM_ROUTER_WIRED_OK")
