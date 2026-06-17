# Seattle building-energy prediction — served as a REST API

A regression model that predicts a building's annual energy use (`SiteEnergyUse`, kBtu) from its characteristics, **productionized as a validated REST API**: trained with scikit-learn, packaged with **BentoML**, input-validated with **Pydantic**, containerized with **Docker**, and deployed on **AWS** (image in **ECR**, served on **EC2**).

The portfolio value here is **MLOps / model-serving** — taking a model out of a notebook and exposing it as a deployable, validated service — not the model's raw accuracy.

## Why it matters

A citizen-friendly API: send a building's features (type, floor area, year built, etc.) and get back a predicted energy consumption. The service embeds its own feature reconstruction and imputation, so the caller only provides raw, human-meaningful inputs.

**Demonstrated competencies:** model serving (BentoML), API design & input validation (Pydantic), containerization (Docker), cloud deployment (AWS ECR + EC2), reproducible inference-time feature engineering, dependency management (Poetry + lockfile).

## Data

Seattle **2016 Building Energy Benchmarking** — public open data (City of Seattle Open Data portal). No private data / PII. The dataset is included at `src/data/2016_Building_Energy_Benchmarking.csv`.

## Approach

EDA → feature engineering (log transforms, ratios, age bins) → comparison of supervised models → selection of a **reduced Random Forest** on the top-10 features → packaging as a BentoML service → Docker → AWS ECR/EC2. The full modeling work is in `src/modelistation.ipynb`.

## Architecture

```
notebook (train) → BentoML save → docker build → push to AWS ECR → run on EC2 (serve)
        client → POST /predict (Pydantic-validated) → feature reconstruction → RF model → prediction
```

## Stack

Python · scikit-learn · BentoML · Pydantic · Docker · AWS (ECR, EC2) · Poetry

## Run locally

```bash
cd src
# 1. Install deps (Poetry, or: pip install -r requirements.txt)
poetry install

# 2. Train + save the model from the notebook (modelistation.ipynb):
#    call save_reduced_energy_model(...) — see src/README.md for the exact snippet.

# 3. Serve the API
bentoml serve service:SeattleEnergyService --reload
#    Swagger UI at http://localhost:3000

# 4. Smoke-test
python test_request.py
```

The BentoML model artifact is produced by step 2 (not shipped in the repo). See [`src/README.md`](src/README.md) for the API usage details and [`src/cloud/deployment.md`](src/cloud/deployment.md) for the Docker → ECR → EC2 deployment recipe.

## Repository layout

```
seattle-energy-prediction-api/
├── README.md
└── src/
    ├── service.py            # BentoML service + /predict endpoint
    ├── schemas.py            # Pydantic input validation (building-type enum + validators)
    ├── features.py           # inference-time feature reconstruction + imputation
    ├── save_to_bentoml.py    # save the trained model into the BentoML store
    ├── test_request.py       # local smoke test
    ├── bentofile.yaml        # BentoML build (service, model, deps)
    ├── pyproject.toml / poetry.lock / requirements.txt
    ├── modelistation.ipynb   # EDA → feature engineering → model selection
    ├── data/                 # Seattle 2016 benchmarking CSV
    └── cloud/deployment.md    # AWS ECR/EC2 deployment recipe (placeholders only)
```
