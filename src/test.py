# src/diagnose_connectivity.py
import os, sys, json, time
import requests

GITHUB = "https://api.github.com"
PYPISTATS = "https://pypistats.org/api"

def show(title, value):
    print(f"[{title}] {value}")

def test_github(repo="apache/airflow"):
    print("\n=== GitHub connectivity ===")
    headers = {"Accept": "application/vnd.github+json"}
    tok = os.getenv("GITHUB_TOKEN")
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
        show("GITHUB_TOKEN", f"set (length={len(tok)})")
    else:
        show("GITHUB_TOKEN", "NOT set (will be rate-limited to ~60 req/hr)")

    # 1) Rate limit
    try:
        r = requests.get(f"{GITHUB}/rate_limit", headers=headers, timeout=15)
        show("rate_limit.status", r.status_code)
        if r.ok:
            d = r.json()
            core = d.get("resources", {}).get("core", {})
            show("rate_limit.remaining", core.get("remaining"))
            show("rate_limit.reset_epoch", core.get("reset"))
        else:
            show("rate_limit.body", r.text[:400])
    except Exception as e:
        show("rate_limit.error", repr(e))
        return

    # 2) Repo call
    try:
        r = requests.get(f"{GITHUB}/repos/{repo}", headers=headers, timeout=15)
        show("repo.status", r.status_code)
        if r.ok:
            j = r.json()
            show("repo.name", j.get("full_name"))
            show("repo.stars", j.get("stargazers_count"))
            show("repo.subscribers_count", j.get("subscribers_count"))
        else:
            show("repo.body", r.text[:400])
    except Exception as e:
        show("repo.error", repr(e))

def test_pypistats(package="pandas"):
    print("\n=== PyPI Stats connectivity ===")
    # Aggregates
    try:
        r = requests.get(f"{PYPISTATS}/packages/{package}/recent", timeout=15)
        show("recent.status", r.status_code)
        if r.ok:
            d = r.json().get("data", {})
            show("recent.last_day", d.get("last_day"))
            show("recent.last_week", d.get("last_week"))
            show("recent.last_month", d.get("last_month"))
        else:
            show("recent.body", r.text[:400])
    except Exception as e:
        show("recent.error", repr(e))

    # 180d series
    try:
        r = requests.get(f"{PYPISTATS}/packages/{package}/overall?mirrors=false", timeout=15)
        show("overall.status", r.status_code)
        if r.ok:
            data = r.json().get("data", [])
            show("overall.points", len(data))
        else:
            show("overall.body", r.text[:400])
    except Exception as e:
        show("overall.error", repr(e))

if __name__ == "__main__":
    # Optional: pass repo & package as CLI args
    repo = sys.argv[1] if len(sys.argv) > 1 else "apache/airflow"
    pkg  = sys.argv[2] if len(sys.argv) > 2 else "pandas"
    test_github(repo)
    test_pypistats(pkg)
    print("\nDone.")
