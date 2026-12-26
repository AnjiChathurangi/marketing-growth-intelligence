"""
Marketing campaign URL builder and validator.
"""

import re

from urllib.parse import (
    urlsplit,
    urlunsplit,
    parse_qsl,
    urlencode
)

import pandas as pd

from config.paths import ANALYTICS_REPORT_DIR

# ==========================================
# 01. Standardize UTM values
# ==========================================

def normalize_utm(value: str) -> str:

    """Apply the company's UTM naming convention."""

    if not isinstance(value, str):

        raise ValueError(
            "UTM values must be strings."
        )

    value = value.strip().lower()

    value = re.sub(
        r"[^a-z0-9]+",
        "_",
        value
    )

    value = value.strip("_")

    if not value:

        raise ValueError(
            "UTM value cannot be empty."
        )

    return value

# ==========================================
# 02. Build campaign URLs
# ==========================================

def build_utm_url(

    base_url: str,
    source: str,
    medium: str,
    campaign: str,
    content: str | None = None,
    term: str | None = None,
    campaign_id: str | None = None

) -> str:

    """Create a standardized campaign URL."""

    parts = urlsplit(base_url)

    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
    ):

        raise ValueError(
            "Invalid website URL."
        )

    existing_parameters = [

        (key, value)

        for key, value in parse_qsl(
            parts.query,
            keep_blank_values=True
        )

        if not key.lower().startswith("utm_")

    ]

    utm_parameters = {

        "utm_source": normalize_utm(source),

        "utm_medium": normalize_utm(medium),

        "utm_campaign": normalize_utm(campaign)

    }

    if content is not None:

        utm_parameters["utm_content"] = (
            normalize_utm(content)
        )

    if term is not None:

        utm_parameters["utm_term"] = (
            normalize_utm(term)
        )

    if campaign_id is not None:

        utm_parameters["utm_id"] = (
            normalize_utm(campaign_id)
        )

    query = urlencode(

        existing_parameters
        + list(utm_parameters.items())

    )

    return urlunsplit((

        parts.scheme,
        parts.netloc,
        parts.path,
        query,
        parts.fragment

    ))

# ==========================================
# 03. Campaign demonstration
# ==========================================

def generate_campaign_urls() -> pd.DataFrame:

    """Generate example B2B marketing URLs."""

    campaigns = [

        {
            "campaign_id": "CMP001",
            "base_url": "https://example.com/ai",
            "source": "LinkedIn",
            "medium": "Paid Social",
            "campaign": "AI Consulting Q1",
            "content": "Banner A"
        },

        {
            "campaign_id": "CMP002",
            "base_url": "https://example.com/cloud",
            "source": "Google",
            "medium": "CPC",
            "campaign": "Cloud Migration",
            "term": "Cloud Consulting"
        },

        {
            "campaign_id": "CMP003",
            "base_url": "https://example.com/demo",
            "source": "Newsletter",
            "medium": "Email",
            "campaign": "Product Demo",
            "content": "December Newsletter"
        },

        {
            "campaign_id": "CMP004",
            "base_url": "https://example.com/analytics",
            "source": "Facebook",
            "medium": "Paid Social",
            "campaign": "BI Solutions",
            "content": "Video A"
        },

        {
            "campaign_id": "CMP005",
            "base_url": "https://example.com/webinar",
            "source": "LinkedIn",
            "medium": "Social",
            "campaign": "AI Webinar",
            "content": "Organic Post"
        }

    ]

    results = []

    for campaign in campaigns:

        tracking_url = build_utm_url(
            **campaign
        )

        results.append({

            **campaign,

            "tracking_url": tracking_url

        })

    return pd.DataFrame(results)
# ==========================================
# 04. Execute and export
# ==========================================

def main():

    campaigns = generate_campaign_urls()

    output_dir = (
        ANALYTICS_REPORT_DIR / "ga4"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = (
        output_dir / "utm_campaign_urls.csv"
    )

    campaigns.to_csv(
        output_file,
        index=False
    )

    print("=" * 65)

    print("UTM CAMPAIGN URL GENERATOR")

    print("=" * 65)

    print(f"Campaigns generated: {len(campaigns)}")

    for row in campaigns.itertuples():

        print(f"\nCampaign ID: {row.campaign_id}")

        print(f"Tracking URL: {row.tracking_url}")

    print(f"\nSaved: {output_file}")


if __name__ == "__main__":

    main()

    
