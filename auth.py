import base64
import hmac


def auth_required(settings):
    return bool(settings.get("APP_USER") and settings.get("APP_PASSWORD"))


def is_authorized(header, settings):
    if not auth_required(settings):
        return True
    if not header or not header.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(header[6:], validate=True).decode("utf-8")
        username, password = decoded.split(":", 1)
    except (ValueError, UnicodeDecodeError):
        return False
    return hmac.compare_digest(username, settings["APP_USER"]) and hmac.compare_digest(
        password, settings["APP_PASSWORD"]
    )
