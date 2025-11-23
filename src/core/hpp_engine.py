import pandas as pd
from typing import Dict, List, Optional, Any

# Columns that must exist for basic calculation
REQUIRED_COLUMNS = {"Qty_per_batch", "Price_per_unit"}


def _to_numeric(series: pd.Series) -> pd.Series:
    """Convert series to numeric, NaN -> 0."""
    return pd.to_numeric(series, errors="coerce").fillna(0)


def validate_inputs(df: pd.DataFrame, total_portions: int) -> List[str]:
    """
    Validate ingredient table and total portions.

    Returns list of error messages (empty list = valid).
    """
    errors: List[str] = []

    # Check required columns
    if not REQUIRED_COLUMNS.issubset(df.columns):
        missing = REQUIRED_COLUMNS - set(df.columns)
        errors.append(f"Missing required columns: {', '.join(missing)}")

    # Validate numeric values
    if REQUIRED_COLUMNS.issubset(df.columns):
        qty = _to_numeric(df["Qty_per_batch"])
        price = _to_numeric(df["Price_per_unit"])

        if (qty <= 0).all():
            errors.append("All Qty_per_batch values are zero or invalid.")
        if (price <= 0).all():
            errors.append("All Price_per_unit values are zero or invalid.")

    # Validate total portions
    if total_portions <= 0:
        errors.append("Total portions per batch must be greater than 0.")

    return errors


def calculate_batch_cost(df: pd.DataFrame) -> float:
    """
    Calculate total batch cost from ingredient table.

    Assumes columns Qty_per_batch and Price_per_unit exist.
    """
    qty = _to_numeric(df["Qty_per_batch"])
    price = _to_numeric(df["Price_per_unit"])
    total_cost = float((qty * price).sum())
    return total_cost


def compute_hpp_summary(
    df: pd.DataFrame,
    total_portions: int,
    target_margin: float,
) -> Dict[str, float]:
    """
    Core HPP logic:
    - total batch cost
    - HPP per portion
    - suggested selling price per portion
    """
    if total_portions <= 0:
        raise ValueError("total_portions must be > 0")

    total_batch_cost = calculate_batch_cost(df)
    hpp_per_portion = total_batch_cost / total_portions
    suggested_price = hpp_per_portion * (1 + target_margin / 100.0)

    return {
        "total_batch_cost": total_batch_cost,
        "hpp_per_portion": hpp_per_portion,
        "suggested_price": suggested_price,
    }


def compute_cost_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """
    Build cost breakdown per ingredient, including share percentage.

    Returns a DataFrame with extra columns:
    - Line_cost
    - Share_pct
    """
    out = df.copy()

    qty = _to_numeric(out["Qty_per_batch"])
    price = _to_numeric(out["Price_per_unit"])
    out["Line_cost"] = qty * price

    total = float(out["Line_cost"].sum())
    if total > 0:
        out["Share_pct"] = (out["Line_cost"] / total) * 100.0
    else:
        out["Share_pct"] = 0.0

    return out


def evaluate_margin(
    hpp_per_portion: float,
    target_margin: float,
    current_price: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Evaluate margin health based on current selling price (if provided).

    Returns dict:
    - has_current_price: bool
    - status: one of ["danger", "thin", "healthy", "strong"] or None
    - message: human-readable explanation
    - margin_actual: float or None
    - margin_gap: float or None  (actual - target)
    """
    result: Dict[str, Any] = {
        "has_current_price": False,
        "status": None,
        "message": None,
        "margin_actual": None,
        "margin_gap": None,
    }

    if current_price is None or current_price <= 0:
        return result

    margin_actual = (current_price - hpp_per_portion) / hpp_per_portion * 100.0
    margin_gap = margin_actual - target_margin

    # Simple rule-based classification
    if margin_actual <= 0:
        status = "danger"
        message = "Produk ini merugi (margin ≤ 0%)."
    elif margin_actual < target_margin * 0.5:
        status = "danger"
        message = "Margin sangat tipis dan jauh di bawah target."
    elif margin_actual < target_margin:
        status = "thin"
        message = "Margin di bawah target — pertimbangkan revisi harga atau biaya."
    elif margin_actual <= target_margin * 1.3:
        status = "healthy"
        message = "Margin sehat dan mendekati target."
    else:
        status = "strong"
        message = "Margin sangat kuat — ada ruang untuk promo atau diskon."

    result["has_current_price"] = True
    result["status"] = status
    result["message"] = message
    result["margin_actual"] = margin_actual
    result["margin_gap"] = margin_gap

    return result
