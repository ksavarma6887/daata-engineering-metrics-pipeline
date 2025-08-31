import os, datetime, requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

GITHUB_API = "https://api.github.com"

def _session():
    s = requests.Session()
    retries = Retry(
        total=5, backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    s.mount("https://", HTTPAdapter(max_retries=retries))
    headers = {"Accept": "application/vnd.github+json"}
    tok = os.getenv("GITHUB_TOKEN")
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    s.headers.update(headers)
    return s

def fetch_repo_metrics(repo_full_name: str):
    sess = _session()

    # quick rate check (optional but useful while debugging)
    try:
        rr = sess.get(f"{GITHUB_API}/rate_limit", timeout=15)
        if not rr.ok:
            raise RuntimeError(f"GitHub rate_limit failed {rr.status_code}: {rr.text[:200]}")
    except Exception as e:
        raise RuntimeError(f"GitHub connectivity/rate_limit error: {e}")

    try:
        r = sess.get(f"{GITHUB_API}/repos/{repo_full_name}", timeout=30)
        if not r.ok:
            raise RuntimeError(f"GitHub repo fetch failed {r.status_code}: {r.text[:300]}")
        j = r.json()
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"GitHub request error: {e}")

    # releases count via Link header (minimal request)
    try:
        rel = sess.get(f"{GITHUB_API}/repos/{repo_full_name}/releases?per_page=1", timeout=30)
        if not rel.ok:
            raise RuntimeError(f"GitHub releases fetch failed {rel.status_code}: {rel.text[:300]}")
        link = rel.headers.get("Link", "")
        releases = 0
        if 'rel="last"' in link:
            import re
            m = re.search(r'&page=(\d+)>; rel="last"', link)
            releases = int(m.group(1)) if m else len(rel.json())
        else:
            releases = len(rel.json())
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"GitHub releases request error: {e}")

    return {
        "repo": repo_full_name,
        "as_of_date": datetime.date.today().isoformat(),
        "stars": j.get("stargazers_count"),
        "forks": j.get("forks_count"),
        "open_issues": j.get("open_issues_count"),
        "watchers": j.get("watchers_count"),
        "subscribers_count": j.get("subscribers_count"),
        "default_branch": j.get("default_branch"),
        "last_push": j.get("pushed_at"),
        "releases": releases,
        "raw": j
    }
