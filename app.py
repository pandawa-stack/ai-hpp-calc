import streamlit as st
import pandas as pd

from src.core.hpp_engine import (
    validate_inputs,
    compute_hpp_summary,
    compute_cost_breakdown,
    evaluate_margin,
)
from src.io.loaders import (
    load_ingredients_from_file,
    build_template_workbook,
    build_results_workbook,
)

# =========================================
# PAGE CONFIG
# =========================================
st.set_page_config(
    page_title="AI HPP Calculator",
    page_icon="🍗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================
# HEADER
# =========================================
st.title("🧠 AI HPP Calculator")
st.markdown(
    "Hitung **HPP (Harga Pokok Produksi / COGS)** per porsi dengan cepat dan terstruktur."
)
st.divider()

# =========================================
# SIDEBAR: SETTINGS & TEMPLATE
# =========================================
st.sidebar.header("⚙️ Settings")

currency_symbol = st.sidebar.text_input("Currency symbol", value="Rp")
default_margin = st.sidebar.number_input(
    "Target margin (%)", min_value=0.0, max_value=500.0, value=40.0, step=5.0
)

st.sidebar.caption("Margin ini digunakan untuk menghitung harga jual yang disarankan.")
st.sidebar.markdown("---")

st.sidebar.subheader("📥 Excel Template & Import")

# Download template
template_bytes = build_template_workbook()
st.sidebar.download_button(
    label="⬇️ Download Excel template",
    data=template_bytes,
    file_name="hpp_ingredients_template.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

uploaded_file = st.sidebar.file_uploader(
    "Upload Excel/CSV bahan (opsional)",
    type=["xlsx", "xls", "csv"],
)

if uploaded_file is not None:
    try:
        df_loaded = load_ingredients_from_file(uploaded_file)
        st.session_state.ingredients_df = df_loaded
        st.sidebar.success("Berhasil memuat tabel bahan dari file.")
    except Exception as e:
        st.sidebar.error(f"Gagal memuat file: {e}")

# =========================================
# MAIN: INGREDIENT TABLE
# =========================================
st.subheader("📋 Bahan & Biaya per Batch")

st.markdown(
    "Isi atau sesuaikan tabel berikut dengan bahan yang digunakan untuk **1x batch produksi**.\n"
    "Anda juga bisa meng-upload dari Excel/CSV via sidebar."
)

# Initial data for ingredients table
if "ingredients_df" not in st.session_state:
    st.session_state.ingredients_df = pd.DataFrame(
        {
            "Ingredient": ["Ayam", "Tepung", "Minyak"],
            "Qty_per_batch": [10.0, 2.0, 3.0],
            "Unit": ["kg", "kg", "liter"],
            "Price_per_unit": [30000.0, 12000.0, 15000.0],
        }
    )

ingredients_df = st.data_editor(
    st.session_state.ingredients_df,
    num_rows="dynamic",
    use_container_width=True,
    key="ingredients_editor",
)

# =========================================
# YIELD, MARGIN & CURRENT PRICE
# =========================================
st.subheader("📦 Output, Margin & Harga Jual")

col_yield, col_margin, col_price = st.columns(3)

with col_yield:
    total_portions = st.number_input(
        "Total porsi / unit yang dihasilkan per batch",
        min_value=1,
        value=50,
        step=1,
    )

with col_margin:
    target_margin = st.number_input(
        "Target margin (%) untuk perhitungan ini",
        min_value=0.0,
        max_value=500.0,
        value=default_margin,
        step=5.0,
    )

with col_price:
    current_price = st.number_input(
        "Harga jual saat ini per porsi (opsional)",
        min_value=0.0,
        value=0.0,
        step=100.0,
    )

st.markdown("Klik tombol di bawah untuk menghitung HPP dan harga jual yang disarankan.")

calculate_btn = st.button("🔢 Hitung HPP & Harga Jual", type="primary")

# =========================================
# CALCULATION FLOW (using core.hpp_engine)
# =========================================
if calculate_btn:
    errors = validate_inputs(ingredients_df, total_portions)

    if errors:
        st.error("Terjadi masalah pada input:")
        for e in errors:
            st.markdown(f"- {e}")
    else:
        # Summary HPP
        summary = compute_hpp_summary(
            df=ingredients_df,
            total_portions=total_portions,
            target_margin=target_margin,
        )

        total_batch_cost = summary["total_batch_cost"]
        hpp_per_portion = summary["hpp_per_portion"]
        suggested_price = summary["suggested_price"]

        st.success("Perhitungan berhasil ✅")
        st.markdown("### 📊 Ringkasan Hasil")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                label="Total biaya per batch",
                value=f"{currency_symbol} {total_batch_cost:,.0f}",
            )
        with col2:
            st.metric(
                label="HPP per porsi",
                value=f"{currency_symbol} {hpp_per_portion:,.0f}",
            )
        with col3:
            st.metric(
                label=f"Harga jual disarankan ({target_margin:.0f}% margin)",
                value=f"{currency_symbol} {suggested_price:,.0f}",
            )

        # ---------------------------------
        # Margin decision layer (if current price given)
        # ---------------------------------
        margin_info = evaluate_margin(
            hpp_per_portion=hpp_per_portion,
            target_margin=target_margin,
            current_price=current_price if current_price > 0 else None,
        )

        # tambahkan current_price ke margin_info agar ikut ke export Excel
        margin_info["current_price"] = current_price if current_price > 0 else None

        if margin_info["has_current_price"]:
            st.markdown("### 📈 Analisis Margin Saat Ini")

            colm1, colm2, colm3 = st.columns(3)
            with colm1:
                st.metric(
                    "Harga jual saat ini",
                    f"{currency_symbol} {current_price:,.0f}",
                )
            with colm2:
                st.metric(
                    "Margin aktual (%)",
                    f"{margin_info['margin_actual']:.1f}%",
                )
            with colm3:
                st.metric(
                    "Gap vs target (persen poin)",
                    f"{margin_info['margin_gap']:.1f} pp",
                )

            status = margin_info["status"]
            message = margin_info["message"] or ""

            if status == "danger":
                st.error(f"⚠️ {message}")
            elif status == "thin":
                st.warning(f"🟠 {message}")
            elif status == "healthy":
                st.success(f"🟢 {message}")
            elif status == "strong":
                st.info(f"💚 {message}")
        else:
            st.info(
                "Masukkan **harga jual saat ini per porsi** jika ingin melihat analisis margin aktual.",
                icon="ℹ️",
            )

        st.markdown("---")
        st.markdown("#### 🔍 Detail Perhitungan per Bahan")

        # Cost breakdown per ingredient (with contribution %)
        detail_df = compute_cost_breakdown(ingredients_df)

        detail_df_display = detail_df.copy()
        detail_df_display["Qty_per_batch"] = detail_df_display["Qty_per_batch"].apply(
            lambda x: f"{x:,.2f}"
        )
        detail_df_display["Price_per_unit"] = detail_df_display["Price_per_unit"].apply(
            lambda x: f"{currency_symbol} {x:,.0f}"
        )
        detail_df_display["Line_cost"] = detail_df_display["Line_cost"].apply(
            lambda x: f"{currency_symbol} {x:,.0f}"
        )
        detail_df_display["Share_pct"] = detail_df_display["Share_pct"].apply(
            lambda x: f"{x:,.1f}%"
        )

        st.dataframe(
            detail_df_display.rename(
                columns={
                    "Ingredient": "Bahan",
                    "Qty_per_batch": "Qty per batch",
                    "Unit": "Unit",
                    "Price_per_unit": "Harga per unit",
                    "Line_cost": "Total biaya",
                    "Share_pct": "Kontribusi ke total HPP",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

        # Top 3 contributors (decision hint)
        if "Line_cost" in detail_df.columns:
            st.markdown("#### 🧱 Top 3 Kontributor Biaya")
            top3 = (
                detail_df.sort_values("Line_cost", ascending=False)
                .head(3)
                .reset_index(drop=True)
            )
            for _, row in top3.iterrows():
                name = row["Ingredient"] if "Ingredient" in row else "Bahan"
                st.markdown(
                    f"- **{name}**: "
                    f"{currency_symbol} {row['Line_cost']:,.0f} "
                    f"({row['Share_pct']:.1f}% dari total biaya)"
                )

        # ---------------------------------
        # Excel export button
        # ---------------------------------
        st.markdown("---")
        st.markdown("### 📤 Export ke Excel")

        excel_report_bytes = build_results_workbook(
            ingredients_df=ingredients_df,
            detail_df=detail_df,
            summary=summary,
            margin_info=margin_info,
            currency_symbol=currency_symbol,
        )

        st.download_button(
            label="⬇️ Download HPP report (Excel)",
            data=excel_report_bytes,
            file_name="hpp_calculation_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

else:
    st.info(
        "Isi tabel bahan, total porsi, dan (opsional) harga jual saat ini, lalu klik tombol **Hitung HPP & Harga Jual**.",
        icon="ℹ️",
    )

# =========================================
# FOOTER
# =========================================
st.divider()
st.caption("Pandawa Stack — AI-inspired tools for real business operations.")
