"""Small OpenAI-compatible chat-completions client using environment variables."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class AIProviderError(RuntimeError):
    """Raised when AI configuration or a provider request fails."""


def _parse_json_object(content: object) -> dict:
    """Parse provider JSON, tolerating Markdown fences and leading commentary."""
    if isinstance(content, list):
        # Some OpenAI-compatible providers return text content as typed blocks.
        content = "\n".join(
            block.get("text", "") for block in content
            if isinstance(block, dict) and isinstance(block.get("text"), str)
        )
    if not isinstance(content, str):
        raise AIProviderError("AI provider returned an unsupported message content format.")
    cleaned = content.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    # Some compatible providers occasionally emit literal control characters
    # inside JSON strings. Escape those characters without changing normal JSON.
    def escape_string_controls(value: str) -> str:
        output = []
        in_string = False
        escaped = False
        for char in value:
            code = ord(char)
            if in_string:
                if escaped:
                    output.append(char)
                    escaped = False
                elif char == "\\":
                    output.append(char)
                    escaped = True
                elif char == '"':
                    output.append(char)
                    in_string = False
                elif code < 0x20:
                    slash = chr(92)
                    output.append({
                        10: slash + "n",
                        13: slash + "r",
                        9: slash + "t",
                    }.get(code, slash + "u" + f"{code:04x}"))
                else:
                    output.append(char)
            else:
                output.append(char)
                if char == '"':
                    in_string = True
        return "".join(output)

    cleaned = escape_string_controls(cleaned)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        # Recover a JSON object if the model added a short preamble or suffix.
        start = cleaned.find("{")
        if start < 0:
            raise AIProviderError("AI provider response did not contain a JSON object.")
        try:
            parsed, _ = json.JSONDecoder().raw_decode(cleaned[start:])
        except json.JSONDecodeError as exc:
            raise AIProviderError(
                "AI provider response was not valid JSON chat output. "
                "The model may have returned truncated or malformed JSON; retry the request."
            ) from exc
    if not isinstance(parsed, dict):
        raise AIProviderError("AI provider must return a JSON object.")
    return parsed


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
    except (KeyError, IndexError, TypeError) as exc:
        raise AIProviderError("AI provider response did not contain chat message content.") from exc
    data = _parse_json_object(content)
    return data, model
