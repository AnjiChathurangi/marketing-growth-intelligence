"""Customer journey integration and reconciliation tests."""

import pytest

from src.data_generation.journey import (
    read,
    END
)


@pytest.fixture(scope="module")
def tables():

    names = [

        "visitors",
        "website_sessions",
        "website_events",
        "leads",
        "opportunities",
        "customers",
        "subscriptions",
        "payments",
        "marketing_touchpoints"

    ]

    return {
        name: read(name)
        for name in names
    }


@pytest.mark.parametrize(

    "table,expected",

    [

        ("visitors", 80000),

        ("website_sessions", 150000),

        ("leads", 15000),

        ("opportunities", 6000),

        ("customers", 2500),

        ("subscriptions", 2500),

        ("marketing_touchpoints", 200000)

    ]

)
def test_record_counts(
    tables,
    table,
    expected
):

    assert len(tables[table]) == expected


@pytest.mark.parametrize(

    "table,key",

    [

        ("visitors", "visitor_id"),

        ("website_sessions", "session_id"),

        ("website_events", "event_id"),

        ("leads", "lead_id"),

        ("opportunities", "opportunity_id"),

        ("customers", "customer_id"),

        ("subscriptions", "subscription_id"),

        ("payments", "payment_id"),

        ("marketing_touchpoints", "touch_id")

    ]

)
def test_primary_keys(
    tables,
    table,
    key
):

    assert tables[table][key].is_unique

    assert tables[table][key].notna().all()


@pytest.mark.parametrize(

    "child,column,parent",

    [

        (
            "website_sessions",
            "visitor_id",
            "visitors"
        ),

        (
            "website_events",
            "session_id",
            "website_sessions"
        ),

        (
            "leads",
            "visitor_id",
            "visitors"
        ),

        (
            "leads",
            "session_id",
            "website_sessions"
        ),

        (
            "opportunities",
            "lead_id",
            "leads"
        ),

        (
            "customers",
            "opportunity_id",
            "opportunities"
        ),

        (
            "subscriptions",
            "customer_id",
            "customers"
        ),

        (
            "payments",
            "subscription_id",
            "subscriptions"
        ),

        (
            "marketing_touchpoints",
            "visitor_id",
            "visitors"
        )

    ]

)
def test_foreign_keys(
    tables,
    child,
    column,
    parent
):

    assert tables[child][column].isin(

        tables[parent][column]

    ).all()


def test_campaign_click_capacity(tables):

    t = tables["marketing_touchpoints"].dropna(

        subset=["campaign_id"]

    ).copy()

    t["date"] = (
        t.touch_at.dt.normalize()
    )

    keys = [

        "campaign_id",
        "channel_id",
        "date"

    ]

    used = t.groupby(keys).size()

    capacity = read(

        "campaign_daily_performance"

    ).set_index(keys).clicks

    assert used.sum() == 170000

    assert (
        used <= capacity.reindex(used.index)
    ).all()


def test_event_timestamps(tables):

    events = tables["website_events"]

    sessions = tables[
        "website_sessions"
    ].set_index("session_id")

    assert (

        events.event_at

        >= events.session_id.map(
            sessions.started_at
        )

    ).all()

    assert (
        events.event_at < END
    ).all()


def test_lead_event_reconciliation(tables):

    events = tables["website_events"]

    actual = events[

        events.event_name == "generate_lead"

    ].set_index("session_id").event_at

    leads = tables["leads"].set_index(
        "session_id"
    )

    assert actual.sort_index().equals(

        leads.created_at.sort_index()

    )


def test_lead_visitor_uniqueness(tables):

    assert tables["leads"][
        "visitor_id"
    ].is_unique


def test_opportunity_timestamps(tables):

    leads = tables["leads"].set_index(
        "lead_id"
    )

    opportunities = tables["opportunities"]

    assert (

        opportunities.opened_at

        > opportunities.lead_id.map(
            leads.created_at
        )

    ).all()


def test_opportunity_closing_dates(tables):

    opportunities = tables["opportunities"]

    closed = opportunities[

        opportunities.status != "open"

    ]

    assert (

        closed.closed_at
        > closed.opened_at

    ).all()


def test_open_opportunities(tables):

    opportunities = tables["opportunities"]

    pending = opportunities[

        opportunities.status == "open"

    ]

    assert pending.closed_at.isna().all()


def test_customer_reconciliation(tables):

    opportunities = tables["opportunities"]

    won = opportunities[

        opportunities.status == "won"

    ]

    assert set(

        won.opportunity_id

    ) == set(

        tables["customers"].opportunity_id

    )


def test_subscription_customer_uniqueness(tables):

    assert tables["subscriptions"][
        "customer_id"
    ].is_unique


def test_subscription_chronology(tables):

    sub = tables["subscriptions"]

    cancelled = sub.dropna(

        subset=["cancelled_at"]

    )

    assert (

        cancelled.cancelled_at
        > cancelled.start_at

    ).all()


def test_payment_unique_grain(tables):

    payments = tables["payments"]

    assert not payments.duplicated(

        ["subscription_id", "due_at"]

    ).any()


def test_payment_dates(tables):

    sub = tables["subscriptions"]

    payments = tables["payments"].merge(

        sub,

        on="subscription_id",

        how="left",

        validate="m:1",

        suffixes=("", "_plan")

    )

    assert (

        payments.due_at
        >= payments.start_at

    ).all()

    assert (

        payments.due_at

        < payments.cancelled_at.fillna(END)

    ).all()


def test_payment_amounts(tables):

    payments = tables["payments"]

    expected = payments.monthly_cents.where(

        ~payments.failed,

        0

    )

    assert (

        payments.paid_cents == expected

    ).all()


def test_financial_reconciliation(tables):

    payments = tables["payments"]

    invoiced = payments.monthly_cents.sum()

    collected = payments.paid_cents.sum()

    failed = payments.loc[

        payments.failed,

        "monthly_cents"

    ].sum()

    assert invoiced == collected + failed


def test_visit_touchpoints(tables):

    touchpoints = tables[
        "marketing_touchpoints"
    ]

    visits = touchpoints[

        touchpoints.kind == "visit"

    ]

    assert len(visits) == 150000

    assert visits.session_id.is_unique


def test_click_only_touchpoints(tables):

    touchpoints = tables[
        "marketing_touchpoints"
    ]

    clicks = touchpoints[

        touchpoints.kind == "click_only"

    ]

    assert len(clicks) == 50000

    assert clicks.session_id.isna().all()