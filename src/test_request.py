"""
Test local du service BentoML sans dépendance externe (pas de requests).
On utilise urllib (stdlib Python).

Avant de lancer :
  1) bentoml serve service:SeattleEnergyService --reload
  2) puis: python test_request.py
"""

from __future__ import annotations

import json
from urllib import request, error


API_URL = "http://localhost:3000/predict"


def main() -> None:
    payload = {
    "params": {
        "PrimaryPropertyType": "Large Office",
        "NumberofFloors": 10,
        "NumberofBuildings": 1,
        "YearBuilt": 1980,
        "PropertyGFABuilding": 150000,
        "PropertyGFATotal": 170000,
        "LargestPropertyUseTypeGFA": 120000,
        "SecondLargestPropertyUseTypeGFA": 20000,
        "ThirdLargestPropertyUseTypeGFA": 10000,
        "ListOfAllPropertyUseTypes": "Office, Retail"
    }
    }

    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        API_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with request.urlopen(req) as resp:
            body = resp.read().decode("utf-8")
            print("Status:", resp.status)
            print("Body:", body)
    except error.HTTPError as e:
        print("HTTPError:", e.code)
        print(e.read().decode("utf-8"))
    except Exception as e:
        print("Erreur:", repr(e))


if __name__ == "__main__":
    main()
