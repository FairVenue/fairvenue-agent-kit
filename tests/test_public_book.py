import json
from pathlib import Path


def test_public_book_matches_examples() -> None:
    root = Path(__file__).resolve().parents[1]
    api = json.loads((root / "docs/openapi.json").read_text())
    path = "/api/v1/info"
    assert list(api["paths"]) == [path]
    assert list(api["paths"][path]) == ["post"]
    read = api["paths"][path]["post"]
    assert read["security"] == []
    request = read["requestBody"]["content"]["application/json"]["example"]
    assert request == {"type": "native_market"}
    url = api["servers"][0]["url"] + path
    assert url == "https://app.fairvenue.xyz/api/v1/info"
    for filename in ("README.md", "skills/fairvenue/references/native-testnet.md"):
        guide = (root / filename).read_text()
        assert f"--request POST {url}" in guide
        assert json.dumps(request, separators=(",", ":")) in guide
