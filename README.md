# INVERSION-OS

Terrain-informed winter risk screening and policy-gated command support built for **WeMakeDevs × AWS Builder Center Winter Hacks**.

## Who It's For
Highway corridor operators, agricultural planners, and urban air-quality responders along the **Delhi–Agra (Yamuna Expressway)** winter corridor who need transparent, policy-checked screening indicators before acting on fog, frost, and inversion-driven particulate trapping.

## Architecture

    Open-Meteo (Copernicus DEM GLO-90 + Forecast ~11 km + CAMS Air Quality)
      -> Engine 1 (core/): 5x5 Terrain Depression Proxy, Fog/Frost Screening, CAPI, Ventilation
      -> Engine 2 (core/corridor.py, optimizer.py): Demo Checkpoint Corridor & Window Comparison
      -> Engine 3 (agents/): Deterministic Highway, Agri-Frost, Urban Advisors + Evidence Validator
      -> Engine 4 (policy/): Fail-Closed AWS Cedar Gate + SHA-256 Tamper-Evident Audit Chain
      -> Engine 5 (aws_infra/): AWS Lambda Powertools Handler + SAM Template + LocalStack Script
      -> Visual UI (dashboard.py, dashboard.html): Zero-Dependency Local Web Dashboard (127.0.0.1:8000)

## What It Does
1. **Engine 1 (`core/`):** Fetches live Open-Meteo Elevation (Copernicus DEM GLO-90), Weather (~11 km), and CAMS Air Quality feeds to compute 5×5 terrain depression proxies, dew-point spread fog screening, frost exposure, heuristic CAPI, and a custom ventilation proxy.
2. **Engine 2 (`core/corridor.py`, `core/optimizer.py`):** Compares hourly forecast risk across representative Delhi–Agra demonstration checkpoints with missing-data penalties to highlight a lower-risk 3-hour review window (*human review required*).
3. **Engine 3 (`agents/`):** Three explicitly **deterministic** domain advisors (**Highway**, **Agri-Frost**, **Urban Smog**) behind an evidence validator (not LLM agents).
4. **Engine 4 (`policy/`):** Fail-closed **AWS Cedar** authorization (`policy/policies.cedar`) blocking stale telemetry and unapproved high-risk actions, logged to a canonical **SHA-256 hash chain** (`integrity=VALID` / `tamper_detected=true`).
5. **Engine 5 (`aws_infra/`):** Runnable **AWS Lambda Powertools** handler supporting direct invocation and API Gateway proxy events (including `isBase64Encoded` bodies and HTTP `400` validation for malformed JSON or invalid coordinates), plus `aws_infra/template.yaml` and `aws_infra/localstack/init-aws.sh`.
6. **Local Dashboard (`dashboard.py`):** Zero-dependency Python HTTP server opening a live visual dashboard in Chrome (`http://127.0.0.1:8000`) with interactive **Run Live Scan**, **Test Replay**, **Test Stale (120m)**, and **Test Tamper** controls.

## Where AWS Fits (Execution Transparency)
* **AWS Cedar (`policy/policies.cedar`, `policy/cedar_gate.py`):** Real `cedarpy==4.12.2` policy evaluation runs and is verified automatically in Ubuntu GitHub Actions CI. On Android/Termux ARM where Rust wheels do not build locally, the app uses a clearly labeled fail-closed `cedar-compat-local` fallback.
* **AWS Lambda Powertools (`aws_infra/handlers/processor.py`):** Runs locally and in CI for structured JSON logging, metrics, and API Gateway proxy parsing. Duplicate-request replay detection currently uses `in_memory_process` state for local demonstration (not persistent DynamoDB production storage).
* **AWS SAM & LocalStack (`aws_infra/template.yaml`, `aws_infra/localstack/init-aws.sh`):** Included as deployment/emulation definitions; not deployed to a live AWS cloud account in this demo.

## Quick Start

    pip install -r requirements.txt
    python app.py              # CLI end-to-end live demo
    python dashboard.py        # Visual dashboard at http://127.0.0.1:8000
    python -m pytest -v        # Automated test suite

## Verification
* **28/28 passing automated tests** (`tests/test_inversion_os.py`) covering telemetry freshness, terrain classes, fog/frost/CAPI indicators, corridor missing-data penalties, Cedar `PERMIT`/`FORBID` rules, SHA-256 tamper detection, replay detection, direct Lambda events, API Gateway proxy events (including base64), and HTTP `400` input validation.
* **GitHub Actions CI** (`.github/workflows/tests.yml`) runs pinned installs, syntax checks (`compileall`), real `cedarpy==4.12.2` verification, the full `pytest` suite, and a **Gitleaks** secret scan on every push.

## Scientific Limitations, Attribution & Disclosures
* **Data Attribution:** Open-Meteo Weather Forecast (~11 km), CAMS Air Quality, and Copernicus DEM GLO-90 (~90 m). DEM resolution is **not** weather forecast resolution.
* **Scientific Scope:** Terrain depression does not prove cold-air pooling; CAPI is a heuristic potential score (not a calibrated probability); fog/frost outputs are screening indicators (not confirmed observations or crop damage); `PBLH × wind` is a custom ventilation proxy; corridor checkpoints are representative demonstration points (not live highway geometry or certified speed guidance).
* **Audit Scope:** A local SHA-256 hash chain detects tampering relative to a trusted checkpoint, not full-chain rewrites without an external trust anchor.
* **Safety:** Screening proxy only; human review is required before any operational action.
* **AI Disclosure:** Built with Gemini assistance for code generation, review, and debugging.
