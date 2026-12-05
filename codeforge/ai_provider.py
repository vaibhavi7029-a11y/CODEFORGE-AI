"""Small OpenAI-compatible chat-completions client using environment variables."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class AIProviderError(RuntimeError):
    """Raised when AI configuration or a provider request fails."""


def generate_json(system_prompt: str, user_prompt: str) -> tuple[dict, str]:
    """Call a configured OpenAI-compatible provider and parse its JSON response.

    Required: CODEFORGE_AI_API_KEY.
    Optional: CODEFORGE_AI_BASE_URL and CODEFORGE_AI_MODEL.
    """
    api_key = os.getenv("CODEFORGE_AI_API_KEY")
    if not api_key:
        raise AIProviderError(
            "AI is not configured. Set CODEFORGE_AI_API_KEY; do not commit the key."
        )
    base_url = os.getenv(
        "CODEFORGE_AI_BASE_URL", "https://api.openai.com/v1"
    ).rstrip("/")
    model = os.getenv("CODEFORGE_AI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    request = Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # Never include request headers or the API key in error messages.
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise AIProviderError(f"AI provider returned HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise AIProviderError(f"AI provider request failed: {exc}") from exc

    try:
        content = result["choices"][0]["message"]["content"]
        data = json.loads(content)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise AIProviderError("AI provider response was not valid JSON chat output.") from exc
    if not isinstance(data, dict):
        raise AIProviderError("AI provider must return a JSON object.")
    return data, model
