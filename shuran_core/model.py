"""Optional HTTPS Chat Completions provider. No SDK or automatic retries."""

import json
import os
from typing import Protocol
from urllib import parse, request


class Model(Protocol):
    def complete(self, system: str, data: dict) -> str: ...


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class ChatCompletions:
    def __init__(self, endpoint, model, credential):
        url = parse.urlsplit(endpoint)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username
            or url.query
            or url.fragment
        ):
            raise ValueError("Use an HTTPS base URL without embedded credentials")
        if not model or not credential:
            raise ValueError("Configure both SHURAN_MODEL and SHURAN_API_KEY")
        self.endpoint = endpoint.rstrip("/") + "/chat/completions"
        self.model = model
        self._credential = credential

    def complete(self, system, data):
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
            ],
            "max_tokens": 480,
        }
        req = request.Request(
            self.endpoint,
            data=json.dumps(payload).encode(),
            headers={
                "Authorization": "Bearer " + self._credential,
                "Content-Type": "application/json",
            },
        )
        with request.build_opener(NoRedirect).open(req, timeout=35) as response:
            result = json.loads(response.read(1048576))
        text = result["choices"][0]["message"]["content"]
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty model response")
        return text.strip()


def configured():
    if not (os.getenv("SHURAN_MODEL") or os.getenv("SHURAN_API_KEY")):
        return None
    return ChatCompletions(
        os.getenv("SHURAN_BASE_URL") or "https://api.openai.com/v1",
        os.getenv("SHURAN_MODEL"),
        os.getenv("SHURAN_API_KEY"),
    )
