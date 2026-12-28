FROM docker.io/apache/superset:6.1.0@sha256:16b50bbef6648912a79e3293d418fefa743ce555d36c5af6b85d859119ed7f88
USER root
RUN printf '%s\n' \
      'psycopg2-binary==2.9.11 --hash=sha256:5f3f2732cf504a1aa9e9609d02f79bea1067d99edf844ab92c247bbca143303b' \
      'authlib==1.9.1 --hash=sha256:8b9be8b1e5174dcbf5520e984f1a22dc2edae5b6e40a61d4cedbf86b97e9e69b' \
      'joserfc==1.6.8 --hash=sha256:22fb31a69094a5e6f44632002a9df2c30c941fc6c8ce1b037e92c03de954cf9f' \
      >/tmp/homelab-requirements.txt \
    && uv pip install --python /app/.venv/bin/python --no-deps --only-binary :all: --require-hashes -r /tmp/homelab-requirements.txt \
    && rm /tmp/homelab-requirements.txt
USER superset
