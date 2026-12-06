"""Clean the raw downloads into two analysis tables in data/processed/.

- stores.csv: one row per branded coffee store (Starbucks, Costa, Caffe Nero, Pret),
  with brand and location format inferred from the name and address.
- local_authorities.csv: one row per Great Britain local authority with store counts,
  population, age mix, employment and food-outlet density.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"

# FSA authority names that differ from ONS names (the rest match after normalising).
NAME_FIXES = {
    "Anglesey": "Isle of Anglesey",
    "Blackburn": "Blackburn with Darwen",
    "City of London Corporation": "City of London",
    "Comhairle nan Eilean Siar (Western Isles)": "Na h-Eileanan Siar",
    "Herefordshire": "Herefordshire, County of",
    "Hull City": "Kingston upon Hull, City of",
}
PORT_AUTHORITIES = {"Hull and Goole Port", "River Tees"}  # no resident population


def norm(name):
    s = name.lower().replace("&", "and")
    s = re.sub(r"\b(city of|city|council|county|borough|district|royal borough of|"
               r"london borough of|metropolitan)\b", "", s)
    return re.sub(r"[^a-z]", "", s)


def classify_brand(name):
    n = re.sub(r"\s+", " ", str(name).lower().strip())
    if "express" in n:  # self-serve machines and kiosks, not stores
        return None
    if n.startswith("starbucks"):
        return "Starbucks"
    if re.match(r"^costa\b", n) and (
        "coffee" in n or re.match(r"^costa( ltd| limited| cafe| drive.*| @.*| at .*)?$", n)
    ):
        return "Costa"
    if re.match(r"^caff?[eè] nero\b", n):
        return "Caffe Nero"
    if re.match(r"^pret[ -]+a[ -]+man", n):
        return "Pret"
    return None


CONCESSION_HOSTS = r"\b(tesco|next|sainsbury|asda|waitrose|morrisons|dobbies|ikea|homebase|" \
                   r"debenhams|boots|whsmith|b&q|marks|m&s|john lewis|frasers|primark)\b"


def classify_format(row):
    name = str(row.BusinessName).lower()
    addr = " ".join(str(row[c]) for c in ["AddressLine1", "AddressLine2", "AddressLine3",
                                          "AddressLine4"] if pd.notna(row[c])).lower()
    text = f"{name} {addr}"
    if "drive" in name or "drive thru" in addr or "drive-thru" in addr:
        return "Drive-thru"
    if re.search(r"\b(station|airport|terminal|services|motorway|service area|port)\b", text):
        return "Travel hub"
    if "@" in name or " at " in name or re.search(CONCESSION_HOSTS, addr):
        return "In-store concession"
    if re.search(r"(retail park|shopping centre|shopping center|shopping park|outlet|mall)", text):
        return "Retail park / mall"
    return "High street / other"


def load_population():
    p = pd.read_csv(RAW / "ons_population.csv")
    wide = p.pivot_table(index=["GEOGRAPHY_NAME", "GEOGRAPHY_CODE"], columns="C_AGE_NAME",
                         values="OBS_VALUE").reset_index()
    wide.columns.name = None
    wide = wide.rename(columns={"GEOGRAPHY_NAME": "la_name", "GEOGRAPHY_CODE": "la_code",
                                "All Ages": "population"})
    for band, col in [("Aged 18 to 24", "share_18_24"), ("Aged 25 to 49", "share_25_49"),
                      ("Aged 50 to 64", "share_50_64"), ("Aged 65+", "share_65_plus")]:
        wide[col] = wide[band] / wide["population"]
    return wide[["la_name", "la_code", "population", "share_18_24", "share_25_49",
                 "share_50_64", "share_65_plus"]]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pop = load_population()
    pop["k"] = pop.la_name.map(norm)

    auth = pd.read_csv(RAW / "fsa_authorities.csv")
    auth = auth[~auth.Name.isin(PORT_AUTHORITIES)].copy()
    auth["k"] = auth.Name.replace(NAME_FIXES).map(norm)
    auth = auth.merge(pop[["k", "la_code"]], on="k", how="left")
    missing = auth[auth.la_code.isna()].Name.tolist()
    assert not missing, f"unmatched authorities: {missing}"
    la_lookup = dict(zip(auth.Name, auth.la_code))

    # Stores
    s = pd.read_csv(RAW / "fsa_brand_establishments.csv")
    s["brand"] = s.BusinessName.map(classify_brand)
    s = s[s.brand.notna() & s.LocalAuthorityName.isin(la_lookup)].copy()
    s["la_code"] = s.LocalAuthorityName.map(la_lookup)
    s["format"] = s.apply(classify_format, axis=1)
    s = s.drop_duplicates(["brand", "PostCode", "AddressLine1", "AddressLine2"])
    s = s[~s.la_code.str.startswith("N")]  # Great Britain only (employment data is GB)
    s[["FHRSID", "brand", "format", "BusinessName", "PostCode", "la_code",
       "latitude", "longitude"]].to_csv(OUT / "stores.csv", index=False)

    # Local authorities
    cafes = pd.read_csv(RAW / "fsa_restaurant_cafe_counts.csv")
    cafes = cafes[cafes.Name.isin(la_lookup)]
    cafes["la_code"] = cafes.Name.map(la_lookup)
    cafes = cafes.groupby("la_code", as_index=False).restaurant_cafe_count.sum()

    emp = pd.read_csv(RAW / "ons_bres_employees.csv").rename(
        columns={"GEOGRAPHY_CODE": "la_code", "OBS_VALUE": "employees"})[["la_code", "employees"]]
    region = auth.drop_duplicates("la_code").set_index("la_code").RegionName

    counts = s.pivot_table(index="la_code", columns="brand", values="FHRSID",
                           aggfunc="count", fill_value=0)
    counts.columns = [f"n_{c.lower().replace(' ', '_')}" for c in counts.columns]

    la = (pop.drop(columns="k").merge(emp, on="la_code").merge(cafes, on="la_code", how="left")
          .merge(counts, left_on="la_code", right_index=True, how="left"))
    la = la[~la.la_code.str.startswith("N")].copy()
    la["region"] = la.la_code.map(region)
    brand_cols = [c for c in la.columns if c.startswith("n_")]
    la[brand_cols] = la[brand_cols].fillna(0).astype(int)
    la["n_branded"] = la[brand_cols].sum(axis=1)
    # independent food outlets: remove the chains so the feature doesn't leak the target
    la["other_food_outlets_per_1k"] = (la.restaurant_cafe_count - la.n_branded).clip(lower=0) \
        / la.population * 1000
    la["jobs_per_resident"] = la.employees / la.population
    la["log_population"] = np.log(la.population)
    la.to_csv(OUT / "local_authorities.csv", index=False)

    print(f"stores: {len(s)}  by brand: {s.brand.value_counts().to_dict()}")
    print(f"local authorities: {len(la)}  (dropped port authorities and Northern Ireland)")
    print(s.format.value_counts().to_dict())


if __name__ == "__main__":
    main()
