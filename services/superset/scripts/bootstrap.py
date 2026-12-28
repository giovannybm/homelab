import os
import secrets

from sqlalchemy.engine import URL
from superset import app, db


application = app.create_app()
with application.app_context():
    # Superset initializes its encrypted ORM fields in create_app().
    from superset.connectors.sqla.models import SqlaTable
    from superset.models.core import Database

    security = application.appbuilder.sm
    admin = security.find_user(username="homelab-admin")
    if admin is None:
        admin = security.add_user(
            username="homelab-admin",
            first_name="Homelab",
            last_name="Admin",
            email="admin@superset.lab.giobadillo.dev",
            role=security.find_role("Admin"),
            password=os.environ["ADMIN_PASSWORD"],
        )
        if not admin:
            raise RuntimeError("Could not create the initial administrator")

    # Provision exactly one SSO user without enabling public self-registration.
    sso_username = application.config["ZITADEL_SUPERSET_USERNAME"]
    if security.find_user(username=sso_username) is None:
        sso_user = security.add_user(
            username=sso_username,
            first_name="Giovanny",
            last_name="Badillo",
            email="giovanny@lab.giobadillo.dev",
            role=[security.find_role("Alpha"), security.find_role("sql_lab")],
            password=secrets.token_urlsafe(32),
        )
        if not sso_user:
            raise RuntimeError("Could not provision the approved ZITADEL user")

    sources = (
        ("VictoriaMetrics (SQL mirror)", "victoria_metrics", "node_metrics"),
        ("VictoriaLogs (SQL mirror)", "victoria_logs", "log_counts"),
    )
    for display, database_name, table_name in sources:
        connection = db.session.query(Database).filter_by(database_name=display).one_or_none()
        if connection is None:
            connection = Database(database_name=display)
            db.session.add(connection)
        uri = URL.create(
            "postgresql+psycopg2",
            username="telemetry_reader",
            password=os.environ["READER_PASSWORD"],
            host="postgres",
            database=database_name,
        )
        connection.set_sqlalchemy_uri(uri.render_as_string(hide_password=False))
        connection.expose_in_sqllab = True
        connection.allow_dml = False
        connection.allow_ctas = False
        connection.allow_cvas = False
        db.session.commit()
        if not db.session.query(SqlaTable).filter_by(
            database_id=connection.id, schema="public", table_name=table_name
        ).first():
            dataset = SqlaTable(table_name=table_name, schema="public", database=connection)
            dataset.fetch_metadata()
            dataset.main_dttm_col = "sample_time"
            dataset.owners = [admin]
            db.session.add(dataset)
            db.session.commit()
    print("Initialized metadata, administrator, and two read-only Victoria datasets.")
