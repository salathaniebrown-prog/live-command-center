from pathlib import Path

ci = Path.home() / "projects/GIT-BASH/.github/workflows/git-bash-mesh-ci.yml"
txt = ci.read_text()
if "unittest discover" not in txt:
    step = """
      - name: Run End-to-End ROC & Mesh Test Suite
        run: python -m unittest discover -s tests -v
"""
    ci.write_text(txt + step)
    print("CI_UNITTEST_STEP_ADDED")
