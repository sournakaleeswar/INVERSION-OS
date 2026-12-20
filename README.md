# INVERSION-OS

Terrain-informed winter risk intelligence and policy-gated command support system built for the **WeMakeDevs x AWS Builder Center Winter Hacks** hackathon.

## Who It's For
Highway corridor operators, agricultural planners, and urban air-quality responders along the **Delhi-Agra (Yamuna Expressway)** winter corridor who need transparent screening proxies before acting on fog, frost, and inversion-driven particulate trapping.

## What It Does
1. **Engine 1 (`core/`):** Live Open-Meteo Elevation (Copernicus DEM GLO-90), Weather (~11 km), and Air Quality (~11 km) ingestion for 5x5 terrain depression, dew-point spread fog screening, frost exposure, CAPI, and ventilation proxy.
2. **Engine 2 (`core/corridor.py`, `core/optimizer.py`):** Evaluates checkpoints across the Delhi-Agra corridor over hourly windows with missing-data penalties and outputs a comparative review window (*human review required*).
3. **Engine 3 (`agents/`):** Three deterministic domain advisors (**Highway**, **Agri-Frost**, **Urban Smog**) behind an evidence validator.
4. **Engine 4 (`policy/`):** Fail-closed **AWS Cedar (`policy/policies.cedar`)** policy rules and a canonical **SHA-256 tamper-evident audit chain**.
5. **Engine 5 (`aws_infra/`):** Runnable **AWS Lambda Powertools** handler (`Logger`, `Metrics`, idempotent deduplication), `aws_infra/template.yaml`, and `aws_infra/localstack/init-aws.sh`.

## Where AWS Fits
* **AWS Cedar (`policy/policies.cedar`, `policy/cedar_gate.py`):** Blocks stale telemetry and unapproved high-risk advisories. Uses `cedarpy` when installed; on Android/Termux ARM (no Rust wheel), falls back to a fail-closed local evaluator (`engine="cedar-compat-local"`).
* **AWS Lambda Powertools (`aws_infra/handlers/processor.py`):** Structured JSON logging, metric definitions, and idempotent replay protection.
* **AWS SAM (`aws_infra/template.yaml`):** Ready for deployment to AWS Lambda + API Gateway.

## Quick Start
```bash
pip install -r requirements.txt
python app.py
pytest -v --tb=short
rm -f README.md && cat << 'EOF' > README.md
# INVERSION-OS

Terrain-informed winter risk intelligence and policy-gated command support for **WeMakeDevs x AWS Builder Center Winter Hacks**.

## Who It's For
Highway operators, agricultural planners, and urban air-quality responders along the **Delhi-Agra (Yamuna Expressway)** winter corridor.

## What It Does
1. **Engine 1 (`core/`):** Live Open-Meteo Elevation, Weather, and Air Quality screening (terrain depression, fog, frost, CAPI, ventilation).
2. **Engine 2 (`core/corridor.py`, `core/optimizer.py`):** Delhi-Agra corridor matrix with missing-data penalties and comparative review window.
3. **Engine 3 (`agents/`):** Deterministic Highway, Agri-Frost, and Urban Smog advisors behind an evidence validator.
4. **Engine 4 (`policy/`):** Fail-closed **AWS Cedar** rules (`policy/policies.cedar`) and SHA-256 tamper-evident audit chain.
5. **Engine 5 (`aws_infra/`):** Runnable **AWS Lambda Powertools** handler (`Logger`, `Metrics`, idempotent replay skip) and SAM template.

## Where AWS Fits
* **AWS Cedar:** Blocks stale telemetry and unapproved high-risk advisories. Uses `cedarpy` where supported, with fail-closed `cedar-compat-local` fallback on Android/Termux ARM.
* **AWS Lambda Powertools:** Structured JSON logging, metrics, and idempotency in `aws_infra/handlers/processor.py`.
* **AWS SAM:** Deployment template in `aws_infra/template.yaml`.

## Quick Start
    pip install -r requirements.txt
    python app.py
    pytest -v --tb=short

## Attribution & Disclaimers
* Data: Open-Meteo Weather, Air Quality (CAMS), and Elevation (Copernicus DEM GLO-90).
* Safety: Screening proxy only; human review required.
* AI Disclosure: Built with Gemini assistance for review, code generation, and debugging.
