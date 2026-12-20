import json
import time
import urllib.error
import urllib.request


class ProviderError(Exception):
    def __init__(self, message, retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


PROVIDER_DEFINITIONS = [
    {
        "name": "mistral",
        "api_key_env": "MISTRAL_API_KEY",
        "model_env": "MISTRAL_MODEL",
        "default_model": "mistral-small-latest",
        "endpoint": "https://api.mistral.ai/v1/chat/completions",
        "auth": "bearer",
        "capabilities": ["general", "coding"],
        "tutorial_url": "https://console.mistral.ai/",
    },
    {
        "name": "openai",
        "api_key_env": "OPENAI_API_KEY",
        "model_env": "OPENAI_MODEL",
        "default_model": "gpt-4o-mini",
        "endpoint": "https://api.openai.com/v1/chat/completions",
        "auth": "bearer",
        "capabilities": ["general", "research"],
        "tutorial_url": "https://platform.openai.com/api-keys",
    },
    {
        "name": "anthropic",
        "api_key_env": "ANTHROPIC_API_KEY",
        "model_env": "ANTHROPIC_MODEL",
        "default_model": "claude-sonnet-4-5",
        "endpoint": "https://api.anthropic.com/v1/messages",
        "auth": "anthropic",
        "capabilities": ["general", "coding"],
        "tutorial_url": "https://console.anthropic.com/",
    },
    {
        "name": "xai",
        "api_key_env": "XAI_API_KEY",
        "model_env": "XAI_MODEL",
        "default_model": "grok-4",
        "endpoint": "https://api.x.ai/v1/chat/completions",
        "auth": "bearer",
        "capabilities": ["general", "research"],
        "tutorial_url": "https://console.x.ai/",
    },
]


def get_provider_configs(settings):
    configs = []
    for definition in PROVIDER_DEFINITIONS:
        api_key = settings.get(definition["api_key_env"], "")
        configs.append(
            {
                "name": definition["name"],
                "configured": bool(api_key),
                "model": settings.get(definition["model_env"], definition["default_model"]),
                "capabilities": definition["capabilities"],
                "tutorial_url": definition["tutorial_url"],
                "api_key": api_key,
                "endpoint": definition["endpoint"],
                "auth": definition["auth"],
            }
        )
    configs.append(
        {
            "name": "mock",
            "configured": True,
            "model": "mock",
            "capabilities": ["general"],
            "tutorial_url": None,
            "api_key": "",
            "endpoint": "",
            "auth": "none",
        }
    )
    return configs


def public_provider(config):
    return {
        "name": config["name"],
        "configured": config["configured"],
        "model": config["model"],
        "capabilities": config["capabilities"],
        "tutorial_url": config["tutorial_url"],
    }


def call_provider(config, task, timeout=30):
    if config["name"] == "mock":
        return f"Mock-Antwort für: {task}"
    if not config["configured"]:
        raise ProviderError(f"Provider {config['name']} ist nicht konfiguriert.")
    if config["auth"] == "anthropic":
        payload = {
            "model": config["model"],
            "max_tokens": 1024,
            "messages": [{"role": "user", "content": task}],
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": config["api_key"],
            "anthropic-version": "2023-06-01",
        }
    else:
        payload = {
            "model": config["model"],
            "messages": [{"role": "user", "content": task}],
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config['api_key']}",
        }
    request = urllib.request.Request(
        config["endpoint"],
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    data = request_json(request, timeout)
    return extract_text(data)


def request_json(request, timeout):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            if error.code == 429:
                retry_after = error.headers.get("Retry-After")
                message = "Rate Limit erreicht. Bitte später erneut versuchen."
                if retry_after:
                    message += f" Retry-After: {retry_after} Sekunden."
                raise ProviderError(message, retry_after=retry_after) from error
            if error.code >= 500 and attempt < 2:
                time.sleep(0.5 * (2**attempt))
                continue
            raise ProviderError(f"API-Fehler {error.code}: {body[:300]}") from error
        except urllib.error.URLError as error:
            raise ProviderError(f"Netzwerkfehler: {error.reason}") from error
        except json.JSONDecodeError as error:
            raise ProviderError("Ungültige API-Antwort.") from error
    raise ProviderError("API-Aufruf fehlgeschlagen.")


def extract_text(data):
    if "choices" in data and data["choices"]:
        content = data["choices"][0].get("message", {}).get("content")
        if content:
            return content
    if "content" in data:
        parts = [
            part.get("text", "")
            for part in data["content"]
            if part.get("type") == "text"
        ]
        if parts:
            return "\n".join(parts)
    raise ProviderError("API-Antwort enthielt keinen Text.")
