import pytest

from backend.app.url_validator import InvalidURL, UnsafeURL, is_public_ip, validate_format


def test_valid_url_is_normalised():
    v = validate_format("https://www.Notion.com/product")
    assert v.url == "https://www.notion.com/product"
    assert v.domain == "notion.com" and v.site_name == "Notion"


def test_scheme_added_when_missing():
    assert validate_format("cal.com").url == "https://cal.com/"


@pytest.mark.parametrize("bad", ["", "   ", None, "not a url", "ftp://example.com", "https://", "https://no_tld"])
def test_invalid_urls_rejected(bad):
    with pytest.raises(InvalidURL):
        validate_format(bad)


@pytest.mark.parametrize("unsafe", ["http://localhost:8000", "https://192.168.1.1", "http://127.0.0.1",
                                    "https://user:pw@example.com", "https://example.com:8080", "http://printer.local"])
def test_unsafe_urls_blocked(unsafe):
    with pytest.raises(UnsafeURL):
        validate_format(unsafe)


def test_private_ips_are_not_public():
    assert not is_public_ip("10.0.0.5") and not is_public_ip("169.254.169.254") and not is_public_ip("::1")
    assert is_public_ip("8.8.8.8")
