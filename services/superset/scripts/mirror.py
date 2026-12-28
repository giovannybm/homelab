"""Materialize a limited, read-only BI dataset from the internal Victoria APIs."""

import json
import math
import os
import time
from contextlib import closing
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import psycopg2
from psycopg2.extras import execute_values

STEP = 300
METRICS = {
    "cpu_busy_percent": '100 * (1 - avg by (node) (rate(node_cpu_seconds_total{mode="idle"}[5m])))',
    "memory_used_bytes": "node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes",
    "load_1m": "node_load1",
}


def retry_connection(action, errors):
    # K3s policies may take a few seconds to recognize a newly scheduled job pod.
    for delay in (2, 4, 8, None):
        try:
            return action()
        except HTTPError:
            raise
        except errors:
            if delay is None:
                raise
            time.sleep(delay)


def query(url, params):
    def request():
        with urlopen(Request(url, data=urlencode(params).encode()), timeout=15) as response:
            return json.load(response)

    document = retry_connection(request, (URLError, TimeoutError))
    if document.get("status") != "success":
        raise RuntimeError(f"Query failed at {url}")
    return document["data"]["result"]


def stamp(t):
    return datetime.fromtimestamp(float(t), timezone.utc)


def connect(database):
    return closing(retry_connection(lambda: psycopg2.connect(
        host="postgres", dbname=database, user="telemetry_writer",
        password=os.environ["WRITER_PASSWORD"], connect_timeout=5,
        options="-c statement_timeout=30000",
    ), (psycopg2.OperationalError,)))


def window(cursor, table, end):
    cursor.execute({
        "node_metrics": "SELECT max(sample_time) FROM public.node_metrics",
        "log_counts": "SELECT max(sample_time) FROM public.log_counts",
    }[table])
    latest = cursor.fetchone()[0]
    start = end - 86400 if latest is None else max(end - 86400, min(end, int(latest.timestamp())) - 3 * STEP)
    return {"start": start, "end": end, "step": "300s"}


def metrics(end):
    with connect("victoria_metrics") as conn, conn, conn.cursor() as cur:
        params = window(cur, "node_metrics", end)
        rows = []
        for metric, expression in METRICS.items():
            series = query("http://victoria-metrics.monitoring.svc:8428/api/v1/query_range", {**params, "query": expression})
            rows.extend(
                (stamp(t), item["metric"]["node"], metric, float(v))
                for item in series if item["metric"].get("node")
                for t, v in item["values"] if math.isfinite(float(v))
            )
        if not rows:
            raise RuntimeError("VictoriaMetrics returned no node samples")
        execute_values(cur, """INSERT INTO public.node_metrics (sample_time,node,metric,value) VALUES %s
            ON CONFLICT (sample_time,node,metric) DO UPDATE SET value=EXCLUDED.value""", rows)
        cur.execute("DELETE FROM public.node_metrics WHERE sample_time < now() - interval '7 days'")
        print(f"Mirrored {len(rows)} metric samples.")


def logs(end):
    with connect("victoria_logs") as conn, conn, conn.cursor() as cur:
        params = window(cur, "log_counts", end)
        series = query("http://victoria-logs.monitoring.svc:9428/select/logsql/stats_query_range", {
            **params, "query": "* | stats by (job, node) count() hits",
        })
        rows = [
            (stamp(t), item["metric"].get("node", ""), item["metric"].get("job", ""), int(float(v)))
            for item in series for t, v in item["values"] if math.isfinite(float(v))
        ]
        if not rows:
            raise RuntimeError("VictoriaLogs returned no log counts")
        execute_values(cur, """INSERT INTO public.log_counts (sample_time,node,job,hits) VALUES %s
            ON CONFLICT (sample_time,node,job) DO UPDATE SET hits=EXCLUDED.hits""", rows)
        cur.execute("DELETE FROM public.log_counts WHERE sample_time < now() - interval '3 days'")
        print(f"Mirrored {len(rows)} log count buckets; no log messages are stored here.")


if __name__ == "__main__":
    # Only write completed five-minute buckets. A short overlap handles late telemetry.
    end = int(time.time()) // STEP * STEP - STEP
    metrics(end)
    logs(end)
