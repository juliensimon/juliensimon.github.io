"""Run: uvx --with requests --with pillow pytest infra/test_substack_image_handler.py -q"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import substack_image_handler as sih

CDN = "https://substackcdn.com/image/fetch/f_auto,q_auto:good/https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fa.jpg"
S3 = "https://substack-post-media.s3.amazonaws.com/public/images/a.jpg"


@pytest.mark.parametrize("url", [CDN, S3, "https://SUBSTACKCDN.com/x.png", "https://cdn.substackcdn.com/x.png"])
def test_allowed_urls_pass(url: str) -> None:
    assert sih.is_allowed_image_url(url)


@pytest.mark.parametrize("url", [
    "http://substackcdn.com/x.png",                      # not https
    "https://example.com/x.png",                         # other host
    "https://substackcdn.com.evil.example/x.png",        # look-alike suffix
    "https://evilsubstackcdn.com/x.png",                 # look-alike prefix
    "https://evil.example/substackcdn.com/x.png",        # substring in path
    "https://substackcdn.com@evil.example/x.png",        # userinfo trick
    "https://other-bucket.s3.amazonaws.com/x.png",       # other S3 bucket
    "http://169.254.169.254/latest/meta-data/",          # cloud metadata, private address
    "https://169.254.169.254/",
    "https://127.0.0.1/x.png",
    "https://substackcdn.com:8443/x.png",                # unexpected port
    "file:///etc/passwd",
    "",
])
def test_refused_urls(url: str) -> None:
    assert not sih.is_allowed_image_url(url)


REAL_CDN = (
    "https://substackcdn.com/image/fetch/w_1456,c_limit,f_auto,q_auto:good,fl_progressive:steep/"
    "https%3A%2F%2Fsubstack-post-media.s3.amazonaws.com%2Fpublic%2Fimages%2Fabc.png"
)


def test_real_shaped_cdn_url_passes() -> None:
    assert sih.is_allowed_image_url(REAL_CDN)


@pytest.mark.parametrize("url", [
    "https://substackcdn.com\\@evil.example/x",          # backslash before @: urlparse and urllib3 disagree
    "https://substackcdn.com\\x.png",                    # any backslash
    "https://user:pw@substackcdn.com/x",                  # userinfo on an allowed host
    "https://substackcdn.com/x y.png",                    # space
    "https://substackcdn.com/x\ty.png",                   # tab
    "https://substackcdn.com/x\ny.png",                   # newline
    "https://substackcdn.com/x\x00y.png",                 # NUL
    "https://substackcdn.com/x\x7fy.png",                 # DEL
    " https://substackcdn.com/x.png",                     # leading space
])
def test_parser_confusion_urls_refused(url: str) -> None:
    assert not sih.is_allowed_image_url(url)


def test_guard_host_matches_requests_host() -> None:
    """The host the guard checks is the host urllib3 (used by requests) would connect to."""
    from urllib3.util import parse_url

    for url in (CDN, S3, REAL_CDN):
        assert sih.is_allowed_image_url(url)
        assert parse_url(url).host == sih.urlparse(url).hostname


def test_urllib3_parse_error_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    from urllib3.exceptions import LocationParseError

    def boom(_url: str):
        raise LocationParseError(_url)

    monkeypatch.setattr(sih, "parse_url", boom)
    assert not sih.is_allowed_image_url(S3)


def test_urllib3_host_disagreement_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    class Fake:
        scheme = "https"
        host = "evil.example"

    monkeypatch.setattr(sih, "parse_url", lambda _u: Fake())
    assert not sih.is_allowed_image_url(S3)


class FakeResponse:
    def __init__(self, status: int = 200, location: str = "", body: bytes = b"img") -> None:
        self.status_code = status
        self.headers = {"content-type": "image/jpeg"}
        if location:
            self.headers["location"] = location
        self.content = body

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise sih.requests.HTTPError(str(self.status_code))


def test_refused_url_is_never_fetched_and_logged(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    def boom(*a, **k):
        raise AssertionError("network call for a refused URL")

    monkeypatch.setattr(sih.requests, "get", boom)
    assert sih.download_image("http://169.254.169.254/") is None
    assert "Refused" in capsys.readouterr().out


def test_allowed_url_is_fetched_without_auto_redirects(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def fake_get(url, **kw):
        calls.append((url, kw))
        return FakeResponse()

    monkeypatch.setattr(sih.requests, "get", fake_get)
    assert sih.download_image(S3) == b"img"
    assert calls[0][1]["allow_redirects"] is False


def test_redirect_inside_allowlist_is_followed(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []

    def fake_get(url, **kw):
        seen.append(url)
        return FakeResponse(302, location=S3) if url == CDN else FakeResponse()

    monkeypatch.setattr(sih.requests, "get", fake_get)
    assert sih.download_image(CDN) == b"img"
    assert seen == [CDN, S3]


def test_redirect_leaving_allowlist_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []

    def fake_get(url, **kw):
        seen.append(url)
        return FakeResponse(302, location="http://169.254.169.254/latest/meta-data/")

    monkeypatch.setattr(sih.requests, "get", fake_get)
    assert sih.download_image(S3) is None
    assert seen == [S3]


def test_redirect_loop_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sih.requests, "get", lambda url, **kw: FakeResponse(302, location=S3))
    assert sih.download_image(S3) is None


def test_process_images_skips_refused_url_and_continues(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sih.requests, "get", lambda *a, **k: (_ for _ in ()).throw(AssertionError("network")))
    out = sih.process_images_for_post([{"src": "https://evil.example/a.png", "alt": ""}], tmp_path, "slug", delay=0)
    assert out == {}
