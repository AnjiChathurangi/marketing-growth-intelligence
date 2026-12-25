"""Compare two simulated acquisition channels. Run from the project root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/sample/campaigns.csv"
OUTPUT = ROOT / "reports/channel_kpis.csv"
FIELDS = ("spend_usd", "impressions", "clicks", "leads", "customers", "revenue_usd")


def ratio(numerator, denominator, scale=1):
    """An undefined rate stays blank in CSV. Zero conversions can still be a valid rate."""
    return round(scale * numerator / denominator, 2) if denominator else None


def metrics(row):
    spend, impressions, clicks, leads, customers, revenue = (row[k] for k in FIELDS)
    if min(row[k] for k in FIELDS) < 0:
        raise ValueError("The sample requires nonnegative counts and amounts")
    # This simplified exercise assumes one counted click per lead or more.
    if not impressions >= clicks >= leads >= customers:
        raise ValueError("Impossible funnel counts for this exercise")
    return {
        "ctr_pct": ratio(clicks, impressions, 100),
        "cpl_usd": ratio(spend, leads),
        "lead_to_customer_pct": ratio(customers, leads, 100),
        "ad_cost_per_customer_usd": ratio(spend, customers),
        "roas": ratio(revenue, spend),
    }


def analyze(path=SOURCE):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = [{"channel": r["channel"], **{k: int(r[k]) for k in FIELDS}}
                for r in csv.DictReader(stream)]
    if not rows:
        raise ValueError("No campaign data")
    # Calculate the total rate from summed counts, never by averaging percentages.
    rows.append({"channel": "Total", **{k: sum(r[k] for r in rows) for k in FIELDS}})
    return [{**r, **metrics(r)} for r in rows]


def main():
    rows = analyze()
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(r["channel"], "| CPL (USD)", r["cpl_usd"], "| Lead conversion (%)",
              r["lead_to_customer_pct"], "| ROAS", r["roas"])
    print("Saved", OUTPUT)


if __name__ == "__main__":
    main()
