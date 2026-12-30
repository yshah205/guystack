"""Run from the Requests 1142 checkout using a compatible Python."""
from requests import Request

for method, data, expected in (
    ("GET", None, None),
    ("HEAD", None, None),
    ("POST", None, "0"),
    ("POST", "payload", "7"),
):
    prepared = Request(method, "http://localhost", **({} if data is None else {"data": data})).prepare()
    actual = prepared.headers.get("Content-Length")
    assert actual == expected, (method, data, expected, actual)
