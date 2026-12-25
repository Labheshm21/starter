import json
from collections.abc import Sequence

import httpx2
import openai

from app import llm


def fake_llm(replies: Sequence[object]) -> tuple[openai.OpenAI, list[httpx2.Request]]:
    """A real SDK client whose HTTP replies are faked, plus the requests it has sent."""
    requests: list[httpx2.Request] = []

    def respond(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(
            200,
            json={
                "id": "chatcmpl-fake",
                "object": "chat.completion",
                "created": 0,
                "model": llm.MODEL,
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {
                            "role": "assistant",
                            "content": json.dumps(replies[len(requests) - 1]),
                        },
                    }
                ],
            },
        )

    client = openai.OpenAI(
        api_key="fake",
        base_url=llm.BASE_URL,
        timeout=llm.TIMEOUT_SECONDS,
        max_retries=0,
        http_client=openai.DefaultHttpxClient(transport=httpx2.MockTransport(respond)),
    )
    return client, requests
