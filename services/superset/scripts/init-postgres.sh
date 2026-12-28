#!/bin/sh
set -eu
psql -X -U postgres -d postgres -v ON_ERROR_STOP=1 <<'SQL'
\getenv meta_password META_PASSWORD
\getenv reader_password READER_PASSWORD
\getenv writer_password WRITER_PASSWORD
CREATE ROLE superset_meta LOGIN PASSWORD :'meta_password';
CREATE ROLE telemetry_reader LOGIN PASSWORD :'reader_password';
CREATE ROLE telemetry_writer LOGIN PASSWORD :'writer_password';
ALTER ROLE telemetry_reader SET default_transaction_read_only = on;
ALTER ROLE telemetry_reader SET statement_timeout = '30s';
CREATE DATABASE superset OWNER superset_meta;
CREATE DATABASE victoria_metrics OWNER telemetry_writer;
CREATE DATABASE victoria_logs OWNER telemetry_writer;
REVOKE ALL ON DATABASE superset, victoria_metrics, victoria_logs, postgres, template1 FROM PUBLIC;
GRANT CONNECT ON DATABASE victoria_metrics, victoria_logs TO telemetry_reader;
\connect victoria_metrics
SET ROLE telemetry_writer;
CREATE TABLE public.node_metrics (
  sample_time timestamptz NOT NULL,
  node text NOT NULL,
  metric text NOT NULL,
  value double precision NOT NULL,
  PRIMARY KEY (sample_time, node, metric)
);
GRANT SELECT ON public.node_metrics TO telemetry_reader;
RESET ROLE;
\connect victoria_logs
SET ROLE telemetry_writer;
CREATE TABLE public.log_counts (
  sample_time timestamptz NOT NULL,
  node text NOT NULL,
  job text NOT NULL,
  hits bigint NOT NULL,
  PRIMARY KEY (sample_time, node, job)
);
GRANT SELECT ON public.log_counts TO telemetry_reader;
SQL
