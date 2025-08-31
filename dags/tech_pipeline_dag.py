from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
import os, sys
sys.path.append("/usr/local/airflow/dags/../")  # adjust if needed
from src.run_pipeline import run as run_pipeline

default_args = {
    "owner": "data-eng",
    "retries": 1,
    "retry_delay": timedelta(minutes=10),
}

with DAG(
    dag_id="tech_metrics_daily",
    start_date=datetime(2025, 8, 1),
    schedule_interval="@daily",
    catchup=False,
    default_args=default_args,
    tags=["analytics","oss","tech-metrics"]
) as dag:

    run = PythonOperator(
        task_id="extract_transform_load",
        python_callable=run_pipeline,
        op_kwargs={"config_path": "/usr/local/airflow/dags/config/tech_map.yml"}
    )

    run
