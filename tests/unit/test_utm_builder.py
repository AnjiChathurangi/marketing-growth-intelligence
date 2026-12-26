"""Tests for UTM campaign URL generation."""

import pytest

from urllib.parse import (
    urlsplit,
    parse_qs
)

from src.analytics.utm_builder import (

    normalize_utm,
    build_utm_url,
    generate_campaign_urls

)


def test_lowercase():

    assert normalize_utm(
        "LinkedIn"
    ) == "linkedin"


def test_whitespace():

    assert normalize_utm(
        "  Google  "
    ) == "google"


def test_campaign_normalization():

    assert normalize_utm(
        "AI Consulting Q1"
    ) == "ai_consulting_q1"


def test_special_characters():

    assert normalize_utm(
        "Cloud-Migration!"
    ) == "cloud_migration"


def test_empty_value():

    with pytest.raises(ValueError):

        normalize_utm("   ")


def test_invalid_url():

    with pytest.raises(ValueError):

        build_utm_url(
            "invalid-url",
            "google",
            "cpc",
            "cloud"
        )


def test_required_parameters():

    url = build_utm_url(
        "https://example.com",
        "Google",
        "CPC",
        "Cloud Services"
    )

    params = parse_qs(
        urlsplit(url).query
    )

    assert params["utm_source"] == ["google"]

    assert params["utm_medium"] == ["cpc"]

    assert params["utm_campaign"] == [
        "cloud_services"
    ]


def test_optional_parameters():

    url = build_utm_url(
        "https://example.com",
        "LinkedIn",
        "Paid Social",
        "AI Consulting",
        content="Banner A",
        term="AI",
        campaign_id="CMP001"
    )

    params = parse_qs(
        urlsplit(url).query
    )

    assert params["utm_content"] == ["banner_a"]

    assert params["utm_term"] == ["ai"]

    assert params["utm_id"] == ["cmp001"]


def test_existing_parameters_preserved():

    url = build_utm_url(
        "https://example.com?product=10",
        "Google",
        "CPC",
        "Cloud"
    )

    params = parse_qs(
        urlsplit(url).query
    )

    assert params["product"] == ["10"]


def test_existing_utm_replaced():

    url = build_utm_url(
        "https://example.com?utm_source=old",
        "Google",
        "CPC",
        "Cloud"
    )

    params = parse_qs(
        urlsplit(url).query
    )

    assert params["utm_source"] == ["google"]


def test_campaign_count():

    campaigns = generate_campaign_urls()

    assert len(campaigns) == 5


def test_unique_tracking_urls():

    campaigns = generate_campaign_urls()

    assert campaigns["tracking_url"].is_unique