# INVERSION-OS

Terrain-informed winter risk intelligence and policy-gated command support built for **WeMakeDevs x AWS Builder Center Winter Hacks**.

## Who It's For
Highway corridor operators, agricultural planners, and urban air-quality responders along the **Delhi–Agra (Yamuna Expressway)** winter corridor who need transparent, policy-checked screening proxies before acting on fog, frost, and inversion-driven particulate trapping.

## Architecture

    Open-Meteo (Copernicus DEM GLO-90 + Weather + CAMS Air Quality)
      -> Engine 1 (core/): 5x5 Terrain Depression, Fog, Frost, CAPI, Ventilation
      -> Engine 2 (core/corridor.py, optimizer.py): Delhi-Agra Window Optimizer
      -> Engine 3 (agents/): Highway, Agri-Frost, Urban Advisors + Evidence Validator
      -> Engine 4 (policy/): Fail-Closed AWS Cedar Gate + SHA-256 Audit Chain
      -> Engine 5 (aws_infra/): AWS Lambda Powertools + Idempotency + SAM Template

## What It Does
1. **Engine 1 (`core/`):** Live Open-Meteo Elevation (Copernicus DEM GLO-90), Weather (~11 km), and Air Quality (CAMS) ingestion for 5x5 terrain depression, dew-point spread fog screening, frost exposure, CAPI, and ventilation proxy.
2. **Engine 2 (`core/corridor.py`, `core/optimizer.py`):** Evaluates checkpoints across the Delhi–Agra corridor over hourly windows with missing-data penalties and outputs a comparative review window (*human review required*).
3. **Engine 3 (`agents/`):** Three deterministic domain advisors (**Highway**, **Agri-Frost**, **Urban Smog**) behind an evidence validator.
4. **Engine 4 (`policy/`):** Fail-closed **AWS Cedar** policy rules (`policy/policies.cedar`) and a canonical **SHA-256 tamper-evident audit chain**.
5. **Engine 5 (`aws_infra/`):** Runnable **AWS Lambda Powertools** handler (`Logger`, `Metrics`, idempotent replay skip), `aws_infra/template.yaml`, and `aws_infra/localstack/init-aws.sh`.

## Where AWS Fits
* **AWS Cedar (`policy/policies.cedar`, `policy/cedar_gate.py`):** Blocks stale telemetry and unapproved high-risk advisories. Runs `cedarpy` on Linux/CI with a fail-closed `cedar-compat-local` fallback on Android/Termux ARM.
* **AWS Lambda Powertools (`aws_infra/handlers/processor.py`):** Structured JSON logging, metrics, and idempotent duplicate-event protection.
* **AWS SAM & LocalStack (`aws_infra/template.yaml`, `aws_infra/localstack/init-aws.sh`):** Deployment-ready AWS Lambda + API Gateway template with local emulation setup.

## Quick Start

    pip install -r requirements.txt
    python app.py
    pytest -v --tb=short

## Verification
* **23/23 passing automated tests** (`tests/test_inversion_os.py`) covering telemetry freshness, terrain classes, fog/frost/CAPI physics, corridor penalties, Cedar forbid rules, and audit-chain tamper detection.
* **GitHub Actions CI** (`.github/workflows/tests.yml`) runs automatically on every push.

## Attribution & Disclaimers
* **Data:** Open-Meteo Weather, Air Quality (CAMS), and Elevation (Copernicus DEM GLO-90).
* **Safety:** Screening proxy only; human review required before operational action.
* **AI Disclosure:** Built with Gemini assistance for review, code generation, and debugging.
