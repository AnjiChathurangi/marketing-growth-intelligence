"""
Reusable customer funnel analysis.

Supports ecommerce and B2B marketing funnels.
"""

import numpy as np
import pandas as pd

from config.paths import (
    GA4_DIR,
    ANALYTICS_REPORT_DIR
)


# ==========================================
# 01. Data loading
# ==========================================

def load_funnel_data():

    """Load customer and device funnel datasets."""

    funnel = pd.read_csv(
        GA4_DIR / "customer_funnel.csv"
    )

    devices = pd.read_csv(
        GA4_DIR / "device_funnel.csv"
    )

    return funnel, devices


# ==========================================
# 02. Funnel data validation
# ==========================================

def validate_funnel(
    funnel: pd.DataFrame
) -> None:

    """Validate sequential closed-funnel records."""

    required_columns = {

        "step",
        "stage",
        "active_users"

    }

    missing = required_columns - set(
        funnel.columns
    )

    if missing:

        raise ValueError(
            f"Missing funnel columns: {missing}"
        )

    if len(funnel) < 2:

        raise ValueError(
            "At least two funnel stages are required."
        )

    if funnel[list(required_columns)].isna().any().any():

        raise ValueError(
            "Missing funnel values detected."
        )

    if funnel["stage"].duplicated().any():

        raise ValueError(
            "Duplicate funnel stages detected."
        )

    expected_steps = list(
        range(1, len(funnel) + 1)
    )

    if funnel["step"].tolist() != expected_steps:

        raise ValueError(
            "Invalid funnel step sequence."
        )

    users = funnel["active_users"]

    if not pd.api.types.is_integer_dtype(users):

        raise ValueError(
            "User counts must be integers."
        )

    if (users < 0).any():

        raise ValueError(
            "Negative user counts detected."
        )

    if users.iloc[0] == 0:

        raise ValueError(
            "Initial funnel stage cannot be zero."
        )

    if not users.is_monotonic_decreasing:

        raise ValueError(
            "Closed funnel user counts cannot increase."
        )


# ==========================================
# 02. Funnel data validation
# ==========================================

def validate_funnel(
    funnel: pd.DataFrame
) -> None:

    """Validate sequential closed-funnel records."""

    required_columns = {

        "step",
        "stage",
        "active_users"

    }

    missing = required_columns - set(
        funnel.columns
    )

    if missing:

        raise ValueError(
            f"Missing funnel columns: {missing}"
        )

    if len(funnel) < 2:

        raise ValueError(
            "At least two funnel stages are required."
        )

    if funnel[list(required_columns)].isna().any().any():

        raise ValueError(
            "Missing funnel values detected."
        )

    if funnel["stage"].duplicated().any():

        raise ValueError(
            "Duplicate funnel stages detected."
        )

    expected_steps = list(
        range(1, len(funnel) + 1)
    )

    if funnel["step"].tolist() != expected_steps:

        raise ValueError(
            "Invalid funnel step sequence."
        )

    users = funnel["active_users"]

    if not pd.api.types.is_integer_dtype(users):

        raise ValueError(
            "User counts must be integers."
        )

    if (users < 0).any():

        raise ValueError(
            "Negative user counts detected."
        )

    if users.iloc[0] == 0:

        raise ValueError(
            "Initial funnel stage cannot be zero."
        )

    if not users.is_monotonic_decreasing:

        raise ValueError(
            "Closed funnel user counts cannot increase."
        )

# ==========================================
# 03. Funnel KPI calculations
# ==========================================

def calculate_funnel_metrics(
    funnel: pd.DataFrame
) -> pd.DataFrame:

    """Calculate stage-level funnel performance."""

    validate_funnel(funnel)

    df = funnel.copy()

    initial_users = df["active_users"].iloc[0]

    # Identify subsequent stage

    df["next_stage"] = (
        df["stage"].shift(-1)
    )

    # Identify subsequent user count

    df["next_stage_users"] = (
        df["active_users"].shift(-1)
    )

    # Calculate abandoned users

    df["abandoned_users"] = (

        df["active_users"]
        - df["next_stage_users"]

    )

    # Prevent division by zero

    denominator = (

        df["active_users"].replace(0, np.nan)

    )

    # Stage conversion rate

    df["conversion_rate_pct"] = (

        df["next_stage_users"]
        / denominator
        * 100

    ).round(2)

    # Stage abandonment rate

    df["abandonment_rate_pct"] = (

        df["abandoned_users"]
        / denominator
        * 100

    ).round(2)

    # Percentage remaining from initial users

    df["retention_from_start_pct"] = (

        df["active_users"]
        / initial_users
        * 100

    ).round(2)

    # Total funnel losses

    total_losses = (

        initial_users
        - df["active_users"].iloc[-1]

    )

    # Contribution to total abandonment

    if total_losses > 0:

        df["loss_contribution_pct"] = (

            df["abandoned_users"]
            / total_losses
            * 100

        ).round(2)

    else:

        df["loss_contribution_pct"] = np.nan

    return df

# ==========================================
# 04. Overall funnel performance
# ==========================================

def calculate_funnel_summary(
    funnel: pd.DataFrame
) -> dict:

    """Calculate overall funnel KPIs."""

    df = calculate_funnel_metrics(funnel)

    initial_users = int(
        df["active_users"].iloc[0]
    )

    converted_users = int(
        df["active_users"].iloc[-1]
    )

    lost_users = (
        initial_users - converted_users
    )

    conversion_rate = (

        converted_users
        / initial_users
        * 100

    )

    abandonment_rate = (

        lost_users
        / initial_users
        * 100

    )

    bottleneck_index = (
        df["abandoned_users"].idxmax()
    )

    bottleneck = df.loc[
        bottleneck_index
    ]

    return {

        "initial_users": initial_users,

        "converted_users": converted_users,

        "lost_users": lost_users,

        "overall_conversion_pct": round(
            conversion_rate, 2
        ),

        "overall_abandonment_pct": round(
            abandonment_rate, 2
        ),

        "largest_bottleneck": (
            bottleneck["stage"]
        ),

        "bottleneck_abandonments": int(
            bottleneck["abandoned_users"]
        )

    }


# ==========================================
# 05. Device performance analysis
# ==========================================

def calculate_device_metrics(
    devices: pd.DataFrame
) -> pd.DataFrame:

    """Compare device-level cart conversion."""

    df = devices.copy()

    required = {

        "device",
        "product_viewers",
        "add_to_cart"

    }

    if not required.issubset(df.columns):

        raise ValueError(
            "Missing device columns."
        )

    if df.empty or df.isna().any().any():

        raise ValueError(
            "Invalid device data."
        )

    if df["device"].duplicated().any():

        raise ValueError(
            "Duplicate devices detected."
        )

    if (
        df[["product_viewers", "add_to_cart"]] < 0
    ).any().any():

        raise ValueError(
            "Negative device counts detected."
        )

    if (
        df["add_to_cart"]
        > df["product_viewers"]
    ).any():

        raise ValueError(
            "Cart users exceed product viewers."
        )

    denominator = (

        df["product_viewers"].replace(
            0, np.nan
        )

    )

    df["conversion_rate_pct"] = (

        df["add_to_cart"]
        / denominator
        * 100

    ).round(2)

    df["abandoned_users"] = (

        df["product_viewers"]
        - df["add_to_cart"]

    )

    df["abandonment_rate_pct"] = (

        df["abandoned_users"]
        / denominator
        * 100

    ).round(2)

    return df


# ==========================================
# 06. Growth opportunity simulation
# ==========================================

def simulate_conversion_improvement(

    current_users: int,

    current_conversions: int,

    target_conversion_pct: float

) -> dict:

    """Estimate conversions under a target scenario."""

    if current_users <= 0:

        raise ValueError(
            "Current users must be positive."
        )

    if not 0 <= current_conversions <= current_users:

        raise ValueError(
            "Invalid current conversions."
        )

    if not 0 <= target_conversion_pct <= 100:

        raise ValueError(
            "Target conversion must be between 0 and 100."
        )

    current_rate = (

        current_conversions
        / current_users
        * 100

    )

    expected_conversions = (

        current_users
        * target_conversion_pct
        / 100

    )

    incremental_conversions = (

        expected_conversions
        - current_conversions

    )

    return {

        "current_users": current_users,

        "current_conversions": current_conversions,

        "current_conversion_pct": round(
            current_rate, 2
        ),

        "target_conversion_pct": target_conversion_pct,

        "expected_conversions": round(
            expected_conversions, 2
        ),

        "incremental_conversions": round(
            incremental_conversions, 2
        ),

        "improvement_pp": round(

            target_conversion_pct
            - current_rate,

            2

        )

    }


# ==========================================
# 07. Execute funnel analysis
# ==========================================

def main():

    funnel, devices = load_funnel_data()

    funnel_metrics = calculate_funnel_metrics(
        funnel
    )

    summary = calculate_funnel_summary(
        funnel
    )

    device_metrics = calculate_device_metrics(
        devices
    )

    mobile = device_metrics.set_index(
        "device"
    ).loc["mobile"]

    mobile_scenario = (
        simulate_conversion_improvement(

            current_users=int(
                mobile["product_viewers"]
            ),

            current_conversions=int(
                mobile["add_to_cart"]
            ),

            target_conversion_pct=25

        )
    )

    product_scenario = (
        simulate_conversion_improvement(

            current_users=int(
                funnel["active_users"].iloc[0]
            ),

            current_conversions=int(
                funnel["active_users"].iloc[1]
            ),

            target_conversion_pct=35

        )
    )

    scenarios = pd.DataFrame([

        {
            "scenario": "Mobile conversion",
            **mobile_scenario
        },

        {
            "scenario": "Product conversion",
            **product_scenario
        }

    ])

    output_dir = (
        ANALYTICS_REPORT_DIR / "ga4"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    funnel_metrics.to_csv(

        output_dir / "funnel_performance.csv",

        index=False

    )

    pd.DataFrame([summary]).to_csv(

        output_dir / "funnel_summary.csv",

        index=False

    )

    device_metrics.to_csv(

        output_dir / "device_performance.csv",

        index=False

    )

    scenarios.to_csv(

        output_dir / "growth_scenarios.csv",

        index=False

    )

    print("=" * 70)

    print("CUSTOMER FUNNEL ANALYSIS")

    print("=" * 70)

    for metric, value in summary.items():

        print(f"{metric:<30} {value}")

    print("\nFUNNEL PERFORMANCE\n")

    print(

        funnel_metrics[[

            "stage",
            "active_users",
            "conversion_rate_pct",
            "abandoned_users",
            "abandonment_rate_pct"

        ]].to_string(index=False)

    )

    print("\nDEVICE PERFORMANCE\n")

    print(

        device_metrics.to_string(index=False)

    )

    print("\nGROWTH SCENARIOS\n")

    print(

        scenarios.to_string(index=False)

    )

    print(f"\nReports exported to: {output_dir}")


if __name__ == "__main__":

    main()


