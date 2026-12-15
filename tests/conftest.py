"""Test helpers. Tests never call the real APIs: collectors get a FakeHttp instead of requests.Session."""

import pytest
import requests


class FakeResponse:
    def __init__(self, status_code=200, json_data=None, content=b""):
        self.status_code = status_code
        self._json = json_data
        self.content = content

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} Error")


class FakeHttp:
    """Maps a URL prefix to a FakeResponse (or an exception to raise) and records every call."""

    def __init__(self, routes=None):
        self.routes = dict(routes or {})
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        for prefix in sorted(self.routes, key=len, reverse=True):
            if url.startswith(prefix):
                result = self.routes[prefix]
                if isinstance(result, Exception):
                    raise result
                return result
        return FakeResponse(404)

    def urls(self):
        return [url for url, _ in self.calls]


@pytest.fixture
def fake_http():
    return FakeHttp()
