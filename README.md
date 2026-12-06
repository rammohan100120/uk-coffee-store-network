# UK Coffee Store Network Model

Where can a coffee chain still grow in Great Britain? This project builds a **market-capacity
(whitespace) model** for branded coffee stores across 350 local authorities, using only open
government data. It ranks under-served areas, compares estate mix by store format, and sets out
an illustrative store P&L by format.

![Top 10 whitespace areas](reports/figures/starbucks_whitespace_top10.png)

## Business summary (for non-technical readers)

- **Two things explain most of where coffee chains trade: how many people live there and how
  many people work there.** Jobs per resident (commuters coming in) is the second-strongest
  driver after population. Age mix matters far less.
- **East London is the clearest gap.** Tower Hamlets, Southwark and Hackney have far fewer branded
  coffee stores than their population and workforce support. Outside London, Birmingham, Salford,
  Cornwall and North Yorkshire stand out.
- **Some areas look over-supplied, but for reasons the model can't see.** Edinburgh, Hillingdon
  (Heathrow) and Westminster have more stores than residents and jobs alone predict. Tourism and
  airports drive that demand, so they're the next data to add, not a reason to close stores.
- **Formats differ by brand.** Pret leans on travel hubs (21% of its estate), Costa on in-store
  concessions and drive-thrus, Caffe Nero on the high street (87%). Starbucks sits in between,
  with 14% in travel hubs.
- **Recommendation:** prioritise East London and fast-growing regional cities for new sites, and
  test them against footfall and rent data before committing capital. Use the format mix to pick
  the right store type per site, then check payback with the P&L template.

## Data

| Dataset | Source | Licence |
|---|---|---|
| Food Hygiene Rating Scheme: every registered UK food business, with name, address and local authority | Food Standards Agency API, [api.ratings.food.gov.uk](https://api.ratings.food.gov.uk) | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) |
| Mid-year population estimates by age (2025), dataset NM_2002_1 | ONS via [Nomis](https://www.nomisweb.co.uk) | Open Government Licence v3.0 |
| Business Register and Employment Survey employees (2024), dataset NM_189_1 | ONS via Nomis | Open Government Licence v3.0 |

Contains public sector information licensed under the Open Government Licence v3.0.
The data describes businesses and areas only; there is no personal data in this project.

## Method

1. **Collect** (`src/fetch_data.py`): pull branded coffee stores (Starbucks, Costa, Caffe Nero,
   Pret) and all restaurant/cafe counts from the FSA API, plus ONS population and employment.
2. **Clean** (`src/build_dataset.py`):
   - Match brand names with rules, and drop self-serve "Express" machines.
   - Remove duplicate registrations and map FSA authorities to ONS area codes.
   - Infer each store's format from its name and address: high street, retail park, travel hub,
     in-store concession or drive-thru.
   - Keep Great Britain only, because the employment data doesn't cover Northern Ireland.
3. **Explore**: estate mix by format and brand; store density against population and jobs.
4. **Model** (`src/model.py`): predict branded stores per local authority.
   - **Baseline:** the national stores-per-resident rate times population.
   - **Improved:** Poisson regression on log population, age mix, log jobs per resident,
     independent food-outlet density and region.
   - Gradient boosting was also tested; with 350 areas it overfits, so it lost.
   - Every score uses out-of-fold predictions from 5-fold cross-validation repeated 5 times.
5. **Whitespace:** modelled capacity minus current stores. A brand's gap is its national share
   of the branded estate applied to an area's capacity, minus its current stores there.
6. **Unit economics** (`src/unit_economics.py`): a store P&L template by format, with a
   sensitivity test on transaction volume. **Its inputs are labelled assumptions, not company
   data.**

## Results

| Model | MAE (stores) | R² | Poisson deviance |
|---|---|---|---|
| Baseline (per-capita rate) | 5.26 | 0.41 | 5.55 |
| **Poisson regression** | **3.39** | **0.87** | **1.51** |
| Gradient boosting (Poisson) | 4.35 | 0.60 | 3.40 |

The improved model cuts average error by 36% against the baseline and explains 87% of the
variation in store counts. Full tables are in [`reports/results.md`](reports/results.md) and
[`reports/unit_economics.md`](reports/unit_economics.md).

| | |
|---|---|
| ![Actual vs predicted](reports/figures/actual_vs_predicted.png) | ![Drivers](reports/figures/drivers.png) |

![Format mix](reports/figures/format_mix.png)

## Limitations

- FSA registrations aren't a perfect store list: some closed or pending sites may remain, and
  formats are inferred from text, so drive-thrus are likely under-counted.
- Local authorities are coarse. Site selection needs footfall, rent and competitor distance at
  street level.
- Tourism, airports and student populations aren't in the model yet, which is why Edinburgh and
  Hillingdon look "over-supplied".

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/fetch_data.py      # ~5 minutes; downloads fresh open data to data/raw/
python src/build_dataset.py   # cleans into data/processed/
python src/model.py           # trains, evaluates, writes reports/ and figures
python src/unit_economics.py  # illustrative P&L by format
```

The repo includes the data snapshot used for the results above (fetched December 2026), so
you can skip `fetch_data.py` to reproduce them exactly.
