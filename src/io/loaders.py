import pandas as pd
from io import BytesIO
from typing import Dict, Any

INGREDIENT_COLUMNS = ["Ingredient", "Qty_per_batch", "Unit", "Price_per_unit"]


def get_ingredients_template_df() -> pd.DataFrame:
    """
    Create a simple ingredient template with example rows.
    """
    return pd.DataFrame(
        {
            "Ingredient": ["Ayam", "Tepung", "Minyak"],
            "Qty_per_batch": [10.0, 2.0, 3.0],
            "Unit": ["kg", "kg", "liter"],
            "Price_per_unit": [30000.0, 12000.0, 15000.0],
        }
    )


def _normalize_ingredient_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Ensure the DataFrame has the required ingredient columns.
    Extra columns will be kept, missing required columns will be created as empty.
    """
    df = df.copy()

    for col in INGREDIENT_COLUMNS:
        if col not in df.columns:
            df[col] = None

    # Re-order main columns to the front
    ordered_cols = INGREDIENT_COLUMNS + [c for c in df.columns if c not in INGREDIENT_COLUMNS]
    df = df[ordered_cols]

    return df


def load_ingredients_from_file(uploaded_file) -> pd.DataFrame:
    """
    Load ingredient table from an uploaded file (Excel or CSV).

    Expected columns:
    - Ingredient
    - Qty_per_batch
    - Unit
    - Price_per_unit
    """
    filename = uploaded_file.name.lower()

    if filename.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    elif filename.endswith(".xlsx") or filename.endswith(".xls"):
        df = pd.read_excel(uploaded_file)
    else:
        raise ValueError("Unsupported file format. Use CSV or Excel (.xlsx / .xls).")

    return _normalize_ingredient_df(df)


def _dataframes_to_excel_bytes(sheets: Dict[str, pd.DataFrame]) -> bytes:
    """
    Helper: write multiple DataFrames to an in-memory Excel file.
    """
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
        for sheet_name, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
    buffer.seek(0)
    return buffer.getvalue()


def build_template_workbook() -> bytes:
    """
    Build an Excel template workbook for ingredients.
    """
    ingredients_template = get_ingredients_template_df()
    sheets = {
        "Ingredients": ingredients_template,
    }
    return _dataframes_to_excel_bytes(sheets)


def build_results_workbook(
    ingredients_df: pd.DataFrame,
    detail_df: pd.DataFrame,
    summary: Dict[str, float],
    margin_info: Dict[str, Any],
    currency_symbol: str = "Rp",
) -> bytes:
    """
    Build an Excel workbook containing:
    - Ingredients input
    - Cost breakdown detail
    - Summary & margin analysis
    """
    # Summary sheet
    summary_rows = [
        {"Label": "Total batch cost", "Value": f"{currency_symbol} {summary['total_batch_cost']:,.0f}"},
        {"Label": "HPP per portion", "Value": f"{currency_symbol} {summary['hpp_per_portion']:,.0f}"},
        {"Label": "Suggested selling price", "Value": f"{currency_symbol} {summary['suggested_price']:,.0f}"},
    ]

    if margin_info.get("has_current_price"):
        summary_rows.append(
            {"Label": "Current selling price", "Value": f"{currency_symbol} {margin_info.get('current_price', 0):,.0f}"}
        )
        summary_rows.append(
            {"Label": "Actual margin (%)", "Value": f"{margin_info.get('margin_actual', 0):.1f}%"}
        )
        summary_rows.append(
            {"Label": "Gap vs target (percentage points)", "Value": f"{margin_info.get('margin_gap', 0):.1f} pp"}
        )
        if margin_info.get("status"):
            summary_rows.append(
                {"Label": "Status", "Value": margin_info.get("status")}
            )
        if margin_info.get("message"):
            summary_rows.append(
                {"Label": "Message", "Value": margin_info.get("message")}
            )

    summary_df = pd.DataFrame(summary_rows)

    sheets = {
        "Summary": summary_df,
        "Ingredients": ingredients_df.copy(),
        "Cost_breakdown": detail_df.copy(),
    }

    return _dataframes_to_excel_bytes(sheets)
