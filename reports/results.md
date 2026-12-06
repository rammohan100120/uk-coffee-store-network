# Results

Local authorities: 350 (Great Britain). Branded stores: 4853. Starbucks share of branded estate: 26.1%.

## Model comparison (out-of-fold, 5-fold CV x 5 repeats)

| model                       |   MAE (stores) |   R2 |   Poisson deviance |
|:----------------------------|---------------:|-----:|-------------------:|
| Baseline (per-capita rate)  |           5.26 | 0.41 |               5.55 |
| Poisson regression          |           3.39 | 0.87 |               1.51 |
| Gradient boosting (Poisson) |           4.35 | 0.60 |               3.40 |

Selected model: **Poisson regression**

## Top 10 Starbucks whitespace areas

| la_name          | region                   |   population |   n_branded |   predicted_capacity |   n_starbucks |   n_costa |   starbucks_gap |
|:-----------------|:-------------------------|-------------:|------------:|---------------------:|--------------:|----------:|----------------:|
| Tower Hamlets    | London                   |    334240.00 |          25 |                62.53 |             6 |         7 |           10.35 |
| City of London   | London                   |     15631.00 |          79 |                86.93 |            14 |        12 |            8.73 |
| Southwark        | London                   |    312366.00 |          36 |                50.50 |             6 |        11 |            7.21 |
| Hackney          | London                   |    266241.00 |          12 |                27.39 |             1 |         4 |            6.16 |
| Birmingham       | West Midlands            |   1176960.00 |          69 |                85.95 |            17 |        37 |            5.48 |
| Salford          | North West               |    297004.00 |          10 |                24.48 |             1 |         7 |            5.40 |
| North Yorkshire  | Yorkshire and Humberside |    639133.00 |          41 |                44.56 |             7 |        25 |            4.65 |
| Cornwall         | South West               |    584782.00 |          34 |                36.53 |             5 |        25 |            4.55 |
| Islington        | London                   |    224551.00 |          37 |                45.86 |             8 |         8 |            3.99 |
| Bristol, City of | South West               |    495260.00 |          38 |                41.41 |             7 |        19 |            3.83 |

## Most saturated areas (current stores above modelled capacity)

| la_name           |   n_branded |   predicted_capacity |   whitespace |
|:------------------|------------:|---------------------:|-------------:|
| City of Edinburgh |          82 |                46.39 |       -35.61 |
| Hillingdon        |          54 |                33.84 |       -20.16 |
| Manchester        |          79 |                61.97 |       -17.03 |
| Westminster       |         145 |               128.51 |       -16.49 |
| Wandsworth        |          32 |                19.03 |       -12.97 |

## Estate mix by format (% of each brand's stores)

| brand      |   High street / other |   Retail park / mall |   Travel hub |   In-store concession |   Drive-thru |
|:-----------|----------------------:|---------------------:|-------------:|----------------------:|-------------:|
| Starbucks  |                  69.4 |                 10.5 |         13.5 |                   3.6 |          3.0 |
| Costa      |                  63.1 |                 13.0 |          8.3 |                   9.8 |          5.8 |
| Caffe Nero |                  87.0 |                  3.5 |          8.2 |                   1.2 |          0.0 |
| Pret       |                  74.3 |                  3.6 |         21.2 |                   0.8 |          0.0 |

## Capacity drivers (permutation importance, MAE increase)

|                                           |   MAE increase |
|:------------------------------------------|---------------:|
| Population                                |           9.41 |
| Jobs per resident (commuter inflow, log)  |           6.44 |
| Region                                    |           0.86 |
| Share aged 65+                            |           0.51 |
| Share aged 18-24                          |           0.19 |
| Share aged 25-49                          |           0.01 |
| Other food outlets per 1k residents (log) |           0.00 |
