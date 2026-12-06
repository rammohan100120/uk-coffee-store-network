# Illustrative store P&L by format

**All inputs are assumptions for illustration, not company data.** See `src/unit_economics.py`.

## Base case (£k per year)

|                     |   revenue_k |   cogs_k |   labour_k |   rent_k |   other_opex_k |   store_ebitda_k |   ebitda_margin |   payback_years |
|:--------------------|------------:|---------:|-----------:|---------:|---------------:|-----------------:|----------------:|----------------:|
| High street         |      874.80 |   244.94 |     234.00 |    90.00 |         104.98 |           200.88 |            0.23 |            1.74 |
| Retail park / mall  |      766.08 |   214.50 |     208.00 |    70.00 |          91.93 |           181.65 |            0.24 |            1.76 |
| Drive-thru          |     1160.64 |   324.98 |     286.00 |    60.00 |         139.28 |           350.38 |            0.30 |            2.00 |
| Travel hub          |     1216.80 |   340.70 |     312.00 |   160.00 |         146.02 |           258.08 |            0.21 |            1.55 |
| In-store concession |      450.00 |   126.00 |     130.00 |    25.00 |          54.00 |           115.00 |            0.26 |            1.30 |

## Sensitivity: store EBITDA (£k) as transaction volume changes

|                     |   80% volume |   90% volume |   100% volume |   110% volume |   120% volume |
|:--------------------|-------------:|-------------:|--------------:|--------------:|--------------:|
| High street         |         95.9 |        148.4 |         200.9 |         253.4 |         305.9 |
| Retail park / mall  |         89.7 |        135.7 |         181.6 |         227.6 |         273.6 |
| Drive-thru          |        211.1 |        280.7 |         350.4 |         420.0 |         489.7 |
| Travel hub          |        112.1 |        185.1 |         258.1 |         331.1 |         404.1 |
| In-store concession |         61.0 |         88.0 |         115.0 |         142.0 |         169.0 |
