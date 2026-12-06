"""Download the open datasets used by the project into data/raw/.

Sources (both Open Government Licence v3.0):
- Food Standards Agency, Food Hygiene Rating Scheme API (api.ratings.food.gov.uk):
  every registered food business in the UK, with local authority, address and geocode.
- ONS via Nomis (www.nomisweb.co.uk): mid-year population estimates by age (NM_2002_1)
  and Business Register and Employment Survey employees (NM_189_1).

Run:  python src/fetch_data.py
"""
import io
import json
import time
from pathlib import Path

import pandas as pd
import requests

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
FSA = "https://api.ratings.food.gov.uk"
FSA_HEADERS = {"x-api-version": "2", "Accept": "application/json",
               "User-Agent": "uk-coffee-store-network (open-data portfolio project)"}
NOMIS = "https://www.nomisweb.co.uk/api/v01/dataset"
BRAND_QUERIES = ["Starbucks", "Costa", "Nero", "Pret A Manger"]
RESTAURANT_CAFE_TYPE_ID = 1  # FSA business type "Restaurant/Cafe/Canteen"


def fsa_get(path, params=None):
    for attempt in range(4):
        r = requests.get(f"{FSA}{path}", params=params, headers=FSA_HEADERS, timeout=90)
        if r.status_code == 200:
            return r.json()
        time.sleep(2 ** attempt)
    r.raise_for_status()


def fetch_authorities():
    data = fsa_get("/Authorities")["authorities"]
    keep = ["LocalAuthorityId", "LocalAuthorityIdCode", "Name", "RegionName",
            "EstablishmentCount", "SchemeType"]
    df = pd.DataFrame(data)[keep]
    df.to_csv(RAW / "fsa_authorities.csv", index=False)
    return df


def fetch_cafe_counts(authorities):
    rows = []
    for la_id, name in zip(authorities.LocalAuthorityId, authorities.Name):
        meta = fsa_get("/Establishments", {"localAuthorityId": la_id,
                                            "businessTypeId": RESTAURANT_CAFE_TYPE_ID,
                                            "pageSize": 1, "pageNumber": 1})["meta"]
        rows.append({"LocalAuthorityId": la_id, "Name": name,
                     "restaurant_cafe_count": meta["totalCount"]})
        time.sleep(0.15)
    df = pd.DataFrame(rows)
    df.to_csv(RAW / "fsa_restaurant_cafe_counts.csv", index=False)
    return df


def fetch_brand_establishments():
    rows = []
    for q in BRAND_QUERIES:
        page = 1
        while True:
            res = fsa_get("/Establishments", {"name": q, "pageSize": 1000, "pageNumber": page})
            for e in res["establishments"]:
                geo = e.get("geocode") or {}
                rows.append({
                    "query": q, "FHRSID": e["FHRSID"], "BusinessName": e["BusinessName"],
                    "BusinessType": e["BusinessType"], "LocalAuthorityName": e["LocalAuthorityName"],
                    "LocalAuthorityCode": e["LocalAuthorityCode"],
                    "AddressLine1": e["AddressLine1"], "AddressLine2": e["AddressLine2"],
                    "AddressLine3": e["AddressLine3"], "AddressLine4": e["AddressLine4"],
                    "PostCode": e["PostCode"], "latitude": geo.get("latitude"),
                    "longitude": geo.get("longitude"),
                })
            if page >= res["meta"]["totalPages"]:
                break
            page += 1
            time.sleep(0.3)
    df = pd.DataFrame(rows).drop_duplicates("FHRSID")
    df.to_csv(RAW / "fsa_brand_establishments.csv", index=False)
    return df


def nomis_csv(dataset, params, out_name):
    params = {**params, "geography": "TYPE424", "date": "latest", "measures": "20100",
              "select": "date_name,geography_name,geography_code,c_age_name,obs_value"
              if dataset == "NM_2002_1" else "date_name,geography_name,geography_code,obs_value"}
    r = requests.get(f"{NOMIS}/{dataset}.data.csv", params=params, timeout=120)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    df.to_csv(RAW / out_name, index=False)
    return df


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    auth = fetch_authorities()
    print(f"authorities: {len(auth)}")
    print(f"brand establishments: {len(fetch_brand_establishments())}")
    nomis_csv("NM_2002_1", {"gender": "0", "c_age": "200,205,207,208,209"}, "ons_population.csv")
    nomis_csv("NM_189_1", {"industry": "37748736", "employment_status": "1", "measure": "1"},
              "ons_bres_employees.csv")
    print("ONS population and employees saved")
    print(f"restaurant/cafe counts: {len(fetch_cafe_counts(auth))}")
    (RAW / "SOURCES.json").write_text(json.dumps({
        "fetched_utc": pd.Timestamp.now("UTC").isoformat(),
        "fsa": "Food Standards Agency FHRS API, Open Government Licence v3.0",
        "ons": "ONS mid-year population estimates (NM_2002_1) and BRES employees (NM_189_1) via Nomis, Open Government Licence v3.0",
    }, indent=2))


if __name__ == "__main__":
    main()
