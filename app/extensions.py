from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
try:
    from flask_wtf.csrf import CSRFProtect
except ImportError:
    # Keeps local startup possible in offline environments. requirements.txt
    # installs Flask-WTF in normal setups; this fallback preserves session CSRF.
    import secrets
    import hmac
    from flask import abort, session
    class CSRFProtect:
        def init_app(self, app):
            @app.context_processor
            def csrf_context():
                def csrf_token():
                    token=session.get("_csrf_token")
                    if token is None:
                        token=secrets.token_urlsafe(32); session["_csrf_token"]=token
                    return token
                return {"csrf_token":csrf_token}
            @app.before_request
            def check_csrf():
                if not app.config.get("WTF_CSRF_ENABLED",True): return
                from flask import request
                if request.method in {"POST","PUT","PATCH","DELETE"}:
                    expected=session.get("_csrf_token","")
                    supplied=request.form.get("csrf_token") or request.headers.get("X-CSRFToken","")
                    if not expected or not hmac.compare_digest(expected,supplied): abort(400)

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "main.login"
csrf = CSRFProtect()
