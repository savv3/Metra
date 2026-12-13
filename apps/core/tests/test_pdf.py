import pytest

from apps.core import pdf


@pytest.fixture
def weasyprint():
    try:
        import weasyprint  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("WeasyPrint or Pango is not installed")


def test_pdfs_read_no_files_or_addresses(weasyprint, monkeypatch):
    from weasyprint.urls import URLFetcher

    asked = []
    original = URLFetcher.fetch

    def fetch(self, url, headers=None):
        asked.append((url.split(":")[0], self._allowed_protocols))
        return original(self, url, headers)

    monkeypatch.setattr(URLFetcher, "fetch", fetch)
    dot = (
        "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4"
        "nGNgYGD4DwABBAEAwS2OUAAAAABJRU5ErkJggg=="
    )
    html = (
        '<img src="file:///etc/passwd"><img src="http://127.0.0.1:9/x.png">'
        f'<link rel="stylesheet" href="file:///etc/hosts"><img src="{dot}">'
    )

    assert pdf.html_to_pdf(html).startswith(b"%PDF")
    assert sorted(scheme for scheme, _allowed in asked) == ["data", "file", "file", "http"]
    assert all(allowed == {"data"} for _scheme, allowed in asked)


def test_the_fetcher_refuses_anything_but_data_urls(weasyprint):
    from weasyprint.urls import URLFetcher

    fetcher = URLFetcher(allowed_protocols={"data"})
    for url in ("file:///etc/passwd", "http://127.0.0.1:9/", "https://example.org/"):
        with pytest.raises(ValueError, match="disallowed protocol"):
            fetcher.fetch(url)
