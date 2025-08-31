import os, datetime
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()

def get_snowflake_connection():
    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        role=os.getenv("SNOWFLAKE_ROLE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA")
    )
    return conn

def upsert_github(rec):
    sql = """
    MERGE INTO tech_analytics.mart.tech_github_daily t
    USING (SELECT %s tech,%s repo,%s::DATE as_of_date,%s stars,%s forks,%s open_issues,
                  %s watchers,%s subscribers_count,%s default_branch,%s::TIMESTAMP_NTZ last_push,%s releases) s
    ON t.tech=s.tech AND t.as_of_date=s.as_of_date
    WHEN MATCHED THEN UPDATE SET stars=s.stars,forks=s.forks,open_issues=s.open_issues,watchers=s.watchers,
                                 subscribers_count=s.subscribers_count,default_branch=s.default_branch,last_push=s.last_push,releases=s.releases
    WHEN NOT MATCHED THEN INSERT (tech,repo,as_of_date,stars,forks,open_issues,watchers,subscribers_count,default_branch,last_push,releases)
         VALUES (s.tech,s.repo,s.as_of_date,s.stars,s.forks,s.open_issues,s.watchers,s.subscribers_count,s.default_branch,s.last_push,s.releases);
    """
    with _conn() as cn:
        with cn.cursor() as cur:
            cur.execute(sql, (
                rec["tech"], rec["repo"], rec["as_of_date"], rec["stars"], rec["forks"], rec["open_issues"],
                rec["watchers"], rec["subscribers_count"], rec["default_branch"], rec["last_push"], rec["releases"]
            ))

def upsert_pypi(rec):
    sql = """
    MERGE INTO tech_analytics.mart.tech_pypi_daily t
    USING (SELECT %s tech,%s package,%s::DATE as_of_date,%s downloads_last_day,%s downloads_last_week,%s downloads_last_month,%s downloads_rolling_180d) s
    ON t.tech=s.tech AND t.as_of_date=s.as_of_date
    WHEN MATCHED THEN UPDATE SET downloads_last_day=s.downloads_last_day,downloads_last_week=s.downloads_last_week,
                                 downloads_last_month=s.downloads_last_month,downloads_rolling_180d=s.downloads_rolling_180d
    WHEN NOT MATCHED THEN INSERT (tech,package,as_of_date,downloads_last_day,downloads_last_week,downloads_last_month,downloads_rolling_180d)
         VALUES (s.tech,s.package,s.as_of_date,s.downloads_last_day,s.downloads_last_week,s.downloads_last_month,s.downloads_rolling_180d);
    """
    with _conn() as cn:
        with cn.cursor() as cur:
            cur.execute(sql, (
                rec["tech"], rec["package"], rec["as_of_date"], rec["downloads_last_day"], rec["downloads_last_week"],
                rec["downloads_last_month"], rec["downloads_rolling_180d"]
            ))
