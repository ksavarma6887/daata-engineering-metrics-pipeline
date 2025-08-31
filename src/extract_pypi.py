import datetime, requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

PIPY_STATS = "https://pypistats.org/api"

def _session():
    s = requests.Session()
    retries = Retry(
        total=5, backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    s.mount("https://", HTTPAdapter(max_retries=retries))
    return s

def fetch_pypi_downloads(package: str):
    sess = _session()

    # recent aggregates
    try:
        agg = sess.get(f"{PIPY_STATS}/packages/{package}/recent", timeout=30)
        if not agg.ok:
            raise RuntimeError(f"PyPI Stats recent failed {agg.status_code}: {agg.text[:300]}")
        a = agg.json().get("data", {})
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"PyPI Stats request error (recent): {e}")

    # 180d series
    try:
        ovr = sess.get(f"{PIPY_STATS}/packages/{package}/overall?mirrors=false", timeout=30)
        if not ovr.ok:
            raise RuntimeError(f"PyPI Stats overall failed {ovr.status_code}: {ovr.text[:300]}")
        series = ovr.json().get("data", [])
        # category field often 'without_mirrors' nowadays — sum all to be safe
        rolling_180 = sum(row.get("downloads", 0) for row in series)
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"PyPI Stats request error (overall): {e}")

    return {
        "package": package,
        "as_of_date": datetime.date.today().isoformat(),
        "downloads_last_day": a.get("last_day", 0),
        "downloads_last_week": a.get("last_week", 0),
        "downloads_last_month": a.get("last_month", 0),
        "downloads_rolling_180d": rolling_180,
        "raw_agg": a,
        "raw_series": series
    }
