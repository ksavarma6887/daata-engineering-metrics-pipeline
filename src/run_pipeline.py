import os
import snowflake.connector
import os, yaml
from extract_github import fetch_repo_metrics
from extract_pypi import fetch_pypi_downloads
from validators import GithubRecord, PypiRecord, validate_or_raise
# from load_snowflake import upsert_github, upsert_pypi

DB_ENV      = os.getenv("SNOWFLAKE_DATABASE", "TECH_ANALYTICS")
SCHEMA_MART = os.getenv("SNOWFLAKE_SCHEMA_MART", "MART")
SCHEMA_RAW  = os.getenv("SNOWFLAKE_SCHEMA_RAW", "RAW")
WAREHOUSE   = os.getenv("SNOWFLAKE_WAREHOUSE")
ROLE        = os.getenv("SNOWFLAKE_ROLE")

TBL_GH  = f'{DB_ENV}.{SCHEMA_MART}.TECH_GITHUB_DAILY'
TBL_PY  = f'{DB_ENV}.{SCHEMA_MART}.TECH_PYPI_DAILY'
TBL_RGJ = f'{DB_ENV}.{SCHEMA_RAW}.GITHUB_REPO_JSON'
TBL_RPJ = f'{DB_ENV}.{SCHEMA_RAW}.PYPI_DOWNLOADS_JSON'

def _conn():
    cn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=WAREHOUSE,
        role=ROLE,
        database=DB_ENV,
        schema=SCHEMA_MART,
        autocommit=True,   # keep it simple
    )
    return cn

def _print_context(cur):
    cur.execute("SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE(), CURRENT_DATABASE(), CURRENT_SCHEMA()")
    role, wh, db, sc = cur.fetchone()
    print(f"Snowflake context -> ROLE={role} | WH={wh} | DB={db} | SCHEMA={sc}")

def _ensure_tables(cur):
    cur.execute(f"""
    CREATE TABLE IF NOT EXISTS {TBL_GH} (
      tech STRING, repo STRING, as_of_date DATE,
      stars NUMBER, forks NUMBER, open_issues NUMBER,
      watchers NUMBER, subscribers_count NUMBER,
      default_branch STRING, last_push TIMESTAMP_NTZ, releases NUMBER
    )
    """)
    cur.execute(f"""
    CREATE TABLE IF NOT EXISTS {TBL_PY} (
      tech STRING, package STRING, as_of_date DATE,
      downloads_last_day NUMBER, downloads_last_week NUMBER,
      downloads_last_month NUMBER, downloads_rolling_180d NUMBER
    )
    """)
    # Optional raw JSON landings
    cur.execute(f"CREATE TABLE IF NOT EXISTS {TBL_RGJ} (tech STRING, as_of_date DATE, payload VARIANT)")
    cur.execute(f"CREATE TABLE IF NOT EXISTS {TBL_RPJ} (tech STRING, package STRING, as_of_date DATE, payload VARIANT)")

def _report_rows(cur, qid: str):
    # Look up the last query by ID and print rows affected
    sql = f"""
    SELECT rows_inserted, rows_updated, rows_deleted
    FROM TABLE(INFORMATION_SCHEMA.QUERY_HISTORY_BY_SESSION())
    WHERE query_id = '{qid}'
    """
    cur.execute(sql)
    row = cur.fetchone()
    if row:
        ins, upd, dele = row
        print(f"   ↳ MERGE result: inserted={ins or 0}, updated={upd or 0}, deleted={dele or 0}")
    else:
        print("   ↳ MERGE result: (no query history found for this session/qid)")

def upsert_github(rec: dict):
    sql = f"""
    MERGE INTO {TBL_GH} t
    USING (
      SELECT %s tech,%s repo,%s::DATE as_of_date,%s stars,%s forks,%s open_issues,
             %s watchers,%s subscribers_count,%s default_branch,%s::TIMESTAMP_NTZ last_push,%s releases
    ) s
    ON t.tech = s.tech AND t.as_of_date = s.as_of_date
    WHEN MATCHED THEN UPDATE SET
      stars=s.stars, forks=s.forks, open_issues=s.open_issues, watchers=s.watchers,
      subscribers_count=s.subscribers_count, default_branch=s.default_branch,
      last_push=s.last_push, releases=s.releases
    WHEN NOT MATCHED THEN INSERT
      (tech,repo,as_of_date,stars,forks,open_issues,watchers,subscribers_count,default_branch,last_push,releases)
      VALUES
      (s.tech,s.repo,s.as_of_date,s.stars,s.forks,s.open_issues,s.watchers,s.subscribers_count,s.default_branch,s.last_push,s.releases)
    """
    with _conn() as cn:
        with cn.cursor() as cur:
            # make sure context is correct every call
            if ROLE:      cur.execute(f"USE ROLE {ROLE}")
            if WAREHOUSE: cur.execute(f"USE WAREHOUSE {WAREHOUSE}")
            cur.execute(f"USE DATABASE {DB_ENV}")
            cur.execute(f"USE SCHEMA {SCHEMA_MART}")
            _print_context(cur)
            _ensure_tables(cur)

            print(f"MERGE into {TBL_GH} for tech='{rec['tech']}' date={rec['as_of_date']}")
            cur.execute(sql, (
                rec["tech"], rec["repo"], rec["as_of_date"], rec["stars"], rec["forks"], rec["open_issues"],
                rec["watchers"], rec["subscribers_count"], rec["default_branch"], rec["last_push"], rec["releases"]
            ))
            qid = cur.sfqid  # Snowflake query id of last execute
            _report_rows(cur, qid)

def upsert_pypi(rec: dict):
    sql = f"""
    MERGE INTO {TBL_PY} t
    USING (
      SELECT %s tech,%s package,%s::DATE as_of_date,%s downloads_last_day,%s downloads_last_week,
             %s downloads_last_month,%s downloads_rolling_180d
    ) s
    ON t.tech = s.tech AND t.as_of_date = s.as_of_date
    WHEN MATCHED THEN UPDATE SET
      downloads_last_day=s.downloads_last_day,
      downloads_last_week=s.downloads_last_week,
      downloads_last_month=s.downloads_last_month,
      downloads_rolling_180d=s.downloads_rolling_180d
    WHEN NOT MATCHED THEN INSERT
      (tech,package,as_of_date,downloads_last_day,downloads_last_week,downloads_last_month,downloads_rolling_180d)
      VALUES
      (s.tech,s.package,s.as_of_date,s.downloads_last_day,s.downloads_last_week,s.downloads_last_month,s.downloads_rolling_180d)
    """
    with _conn() as cn:
        with cn.cursor() as cur:
            if ROLE:      cur.execute(f"USE ROLE {ROLE}")
            if WAREHOUSE: cur.execute(f"USE WAREHOUSE {WAREHOUSE}")
            cur.execute(f"USE DATABASE {DB_ENV}")
            cur.execute(f"USE SCHEMA {SCHEMA_MART}")
            _print_context(cur)
            _ensure_tables(cur)

            print(f"MERGE into {TBL_PY} for tech='{rec['tech']}' date={rec['as_of_date']}")
            cur.execute(sql, (
                rec["tech"], rec["package"], rec["as_of_date"],
                rec["downloads_last_day"], rec["downloads_last_week"],
                rec["downloads_last_month"], rec["downloads_rolling_180d"]
            ))
            qid = cur.sfqid
            _report_rows(cur, qid)


def run(config_path="G:/DataEng-tools-metrics-pipeline/config/tech-map.yml"):
    techs = yaml.safe_load(open(config_path, "r"))["tech"]
    for item in techs:
        tech, repo, package = item["tech"], item["repo"], item["package"]

        gh = fetch_repo_metrics(repo)
        gh_payload = {
            "tech": tech, "repo": repo, "as_of_date": gh["as_of_date"],
            "stars": gh["stars"], "forks": gh["forks"], "open_issues": gh["open_issues"],
            "watchers": gh["watchers"], "subscribers_count": gh["subscribers_count"],
            "default_branch": gh["default_branch"], "last_push": gh["last_push"], "releases": gh["releases"]
        }
        validate_or_raise(GithubRecord, gh_payload)
        upsert_github(gh_payload)

        py = fetch_pypi_downloads(package)
        pypi_payload = {
            "tech": tech, "package": package, "as_of_date": py["as_of_date"],
            "downloads_last_day": py["downloads_last_day"], "downloads_last_week": py["downloads_last_week"],
            "downloads_last_month": py["downloads_last_month"], "downloads_rolling_180d": py["downloads_rolling_180d"]
        }
        validate_or_raise(PypiRecord, pypi_payload)
        upsert_pypi(pypi_payload)

if __name__ == "__main__":
    run()

