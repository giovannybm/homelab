FROM docker.io/apache/superset:6.1.0@sha256:16b50bbef6648912a79e3293d418fefa743ce555d36c5af6b85d859119ed7f88
USER root
RUN printf '%s\n' 'psycopg2-binary==2.9.11 --hash=sha256:5f3f2732cf504a1aa9e9609d02f79bea1067d99edf844ab92c247bbca143303b' >/tmp/homelab-postgres-requirements.txt \
    && uv pip install --python /app/.venv/bin/python --no-deps --only-binary :all: --require-hashes -r /tmp/homelab-postgres-requirements.txt \
    && rm /tmp/homelab-postgres-requirements.txt
USER superset
