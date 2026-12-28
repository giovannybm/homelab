import os

from flask import flash, g, redirect, url_for
from flask_appbuilder import expose
from flask_appbuilder.security.forms import LoginForm_db
from flask_appbuilder.security.views import AuthOAuthView
from flask_appbuilder.security.manager import AUTH_OAUTH
from flask_login import login_user
from superset.security import SupersetSecurityManager


OIDC_ISSUER = "https://zitadel.lab.giobadillo.dev"
OIDC_SUBJECT = os.environ["ZITADEL_SUBJECT"]
ZITADEL_SUPERSET_USERNAME = f"zitadel_{OIDC_SUBJECT}"
LOCAL_ADMIN = "homelab-admin"


class HomelabOAuthView(AuthOAuthView):
    @expose("/login/local/", methods=["GET", "POST"])
    def local_login(self):
        if g.user is not None and g.user.is_authenticated:
            return redirect(self.appbuilder.get_url_for_index)
        form = LoginForm_db()
        if form.validate_on_submit():
            user = self.appbuilder.sm.auth_user_db(form.username.data, form.password.data)
            if user is not None:
                login_user(user, remember=False)
                return redirect(self.appbuilder.get_url_for_index)
            flash(str(self.invalid_login_message), "warning")
            return redirect(url_for(".local_login"))
        response = self.render_template(
            "appbuilder/general/security/login_db.html", title="Local administrator sign-in",
            form=form, appbuilder=self.appbuilder,
        )
        return response, 200, {"Cache-Control": "no-store"}


class HomelabSecurityManager(SupersetSecurityManager):
    authoauthview = HomelabOAuthView

    def auth_user_db(self, username, password):
        if username == LOCAL_ADMIN:
            return super().auth_user_db(username, password)
        return None

    def oauth_user_info(self, provider, response=None):
        # Authlib provides these claims only after validating the OIDC ID token.
        claims = (response or {}).get("userinfo") or {}
        if (provider != "zitadel" or claims.get("iss") != OIDC_ISSUER
                or claims.get("sub") != OIDC_SUBJECT):
            return {}
        return {"username": ZITADEL_SUPERSET_USERNAME}

    def set_oauth_session(self, provider, response):
        # Keep access tokens out of the client-side Flask session cookie.
        pass


AUTH_TYPE = AUTH_OAUTH
AUTH_RATE_LIMITED = True
AUTH_RATE_LIMIT = "5 per minute"
CUSTOM_SECURITY_MANAGER = HomelabSecurityManager
OAUTH_PROVIDERS = [
    {
        "name": "zitadel",
        "icon": "fa-key",
        "remote_app": {
            "client_id": os.environ["ZITADEL_CLIENT_ID"],
            "client_secret": os.environ["ZITADEL_CLIENT_SECRET"],
            "server_metadata_url": f"{OIDC_ISSUER}/.well-known/openid-configuration",
            "client_kwargs": {
                "scope": "openid profile email",
                "code_challenge_method": "S256",
                "token_endpoint_auth_method": "client_secret_basic",
            },
        },
    },
]

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]
SQLALCHEMY_DATABASE_URI = "postgresql+psycopg2://superset_meta:{}@postgres/superset".format(
    os.environ["META_PASSWORD"]
)
ENABLE_PROXY_FIX = True
PROXY_FIX_CONFIG = {"x_for": 1, "x_proto": 1, "x_host": 1, "x_port": 0, "x_prefix": 0}
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
AUTH_USER_REGISTRATION = False
PREVENT_UNSAFE_DB_CONNECTIONS = True
SQLLAB_TIMEOUT = 30
SQL_MAX_ROW = 10000
