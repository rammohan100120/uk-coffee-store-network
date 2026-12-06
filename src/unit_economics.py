"""Illustrative store P&L by format, with a sensitivity test on the biggest driver.

IMPORTANT: every input below is an ASSUMPTION for illustration, not company data.
The point is the structure (which P&L lines move with which driver), so a reviewer
can swap in real figures. Edit ASSUMPTIONS and rerun.

Run:  python src/unit_economics.py
"""
from pathlib import Path

import pandas as pd

REP = Path(__file__).resolve().parents[1] / "reports"

ASSUMPTIONS = pd.DataFrame({
    #                     transactions/day, avg ticket £, rent £k/yr, fit-out £k, staff FTE
    "High street":        [450, 5.40, 90, 350, 9],
    "Retail park / mall": [380, 5.60, 70, 320, 8],
    "Drive-thru":         [520, 6.20, 60, 700, 11],
    "Travel hub":         [650, 5.20, 160, 400, 12],
    "In-store concession":[250, 5.00, 25, 150, 5],
}, index=["transactions_per_day", "avg_ticket_gbp", "rent_k", "fitout_k", "staff_fte"]).T

COGS_PCT, OTHER_OPEX_PCT, COST_PER_FTE_K, TRADING_DAYS = 0.28, 0.12, 26.0, 360


def store_pnl(a, volume_factor=1.0):
    revenue = a.transactions_per_day * volume_factor * a.avg_ticket_gbp * TRADING_DAYS / 1000
    cogs = revenue * COGS_PCT
    labour = a.staff_fte * COST_PER_FTE_K
    other = revenue * OTHER_OPEX_PCT
    ebitda = revenue - cogs - labour - a.rent_k - other
    return pd.DataFrame({"revenue_k": revenue, "cogs_k": cogs, "labour_k": labour,
                         "rent_k": a.rent_k, "other_opex_k": other, "store_ebitda_k": ebitda,
                         "ebitda_margin": ebitda / revenue,
                         "payback_years": a.fitout_k / ebitda.where(ebitda > 0)})


def main():
    base = store_pnl(ASSUMPTIONS).round(2)
    sens = pd.DataFrame({f"{int(f * 100)}% volume": store_pnl(ASSUMPTIONS, f).store_ebitda_k
                         for f in (0.8, 0.9, 1.0, 1.1, 1.2)}).round(1)
    text = ("# Illustrative store P&L by format\n\n"
            "**All inputs are assumptions for illustration, not company data.** "
            "See `src/unit_economics.py`.\n\n## Base case (£k per year)\n\n"
            + base.to_markdown(floatfmt=".2f")
            + "\n\n## Sensitivity: store EBITDA (£k) as transaction volume changes\n\n"
            + sens.to_markdown(floatfmt=".1f") + "\n")
    (REP / "unit_economics.md").write_text(text)
    print(base.to_string()); print(sens.to_string())


if __name__ == "__main__":
    main()
