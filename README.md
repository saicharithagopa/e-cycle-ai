# E-Cycle AI

E-Cycle AI helps a user decide whether an old electronic device should be **repaired**, **reused**, or **recycled**. The user uploads a photo, answers three basic questions, and may add details such as a model number, battery health, water damage, symptoms, and accessories.

The application returns:

- one recommended pathway: Repair, Reuse, or Recycle;
- a Circularity Score;
- the four factor scores behind the decision;
- a plain-language explanation;
- a matched catalog model when a known model number is supplied;
- a fair-value estimate with a range; and
- a saved assessment record.

The uploaded photo is processed for the assessment and is **not stored** in the database.

**Repository:** https://github.com/saicharithagopa/e-cycle-ai

**Team:** Group 2 — Sai Charitha Gopa and Tejesh, CS 690 Software Development Project.

## Current status

The final classroom build is verified locally:

- 34 automated tests pass;
- coverage is about 96%;
- the demo cases produce REUSE 74.0 and RECYCLE 52.0;
- the database initialises on startup; and
- the web form and API run from one FastAPI process.

Known limits are listed near the end of this README. In particular, user accounts and a trained image recognizer are not part of the current build. The classroom build is live on AWS Elastic Beanstalk at http://e-cycle-ai-env.eba-rfwwpjan.us-east-1.elasticbeanstalk.com and will stay online until grading is complete.

## Features

### Guided assessment

The form accepts a device photo and three basic facts: age, whether the device powers on, and physical condition. Optional details can improve the decision and value estimate.

### Explainable decision

The decision engine combines four weighted factors:

- repairability: 30%;
- reuse potential: 30%;
- recyclability: 20%; and
- material recovery: 20%.

Recycle wins only when it is strictly the strongest pathway. Repair wins a repair/reuse tie. The result includes factor scores and an explanation so the user can see why the pathway was chosen.

### Model-number lookup

A known model number can identify the exact device and fill in known details such as brand. Matching ignores case and punctuation. Lookup is optional: an unknown model number does not block the assessment.

Example: `A2442` matches the MacBook Pro 14-inch (2021).

### Fair-value estimate

The valuation module starts from a typical used-market base price for the matched model or device category. It adjusts for age, condition, power state, battery health, water damage, and selected symptoms. The result is rounded and shown with a fair range.

The value is an estimate only. It is not a buy-back offer or a guaranteed selling price.

### Privacy and error handling

- Photos are not persisted.
- Unsupported or oversized uploads are rejected with a clear message.
- Invalid numbers are rejected by validation.
- Unknown models and assessments return clear not-found responses.
- Results are rendered safely as text in the browser.

## Architecture

```text
Browser form
    |
    v
FastAPI application
    |-- classifier interface
    |-- knowledge base
    |-- decision engine
    |-- model catalog
    |-- valuation module
    `-- SQLAlchemy
            |
            v
        SQLite database
```

The frontend and backend are served by the same FastAPI process for the classroom build. There is no separate frontend build step and no separate database server for local use.

## Prerequisites

- Git
- Python 3.12
- A modern web browser

Use Python 3.12 for this project. Do not assume that a command named `python3` points to Python 3.12 on every machine; check the version before creating the environment.

## Clone and run locally

Clone the repository and enter the project folder:

```bash
git clone https://github.com/saicharithagopa/e-cycle-ai.git
cd e-cycle-ai
```

Check the Python version:

```bash
python3.12 --version
```

Create and activate a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python --version
```

Install the project dependencies and the coverage tool used by the test command:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pytest-cov
```

Start the application:

```bash
uvicorn e_cycle_ai.main:app --host 127.0.0.1 --port 8000
```

Open the application in a browser:

```text
http://127.0.0.1:8000
```

Keep the server terminal open while using the application. Press `Ctrl+C` in that terminal to stop the server.

## Verify the demo

1. Enter model number `A2442` and choose **Look up**. The app should identify a MacBook Pro 14-inch (2021) and fill in Apple as the brand.
2. Upload a laptop photo. Enter age `4`, powers on, and good condition. Choose **Analyze**. The expected result is **REUSE 74.0** with a fair value of about **$760 ($645–$875)**.
3. Add battery health `25` and water damage. Choose **Analyze** again. The expected result is **RECYCLE 52.0** with a fair value of about **$390 ($330–$450)**.
4. Try a non-photo file. The app should reject it with a clear unsupported-file message.

## Environment variables

No secret is required for the local classroom build. These optional variables override local defaults:

| Variable | Purpose | Local default |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy database connection string | Local SQLite file `e_cycle_ai.db` |
| `UPLOAD_MAX_MB` | Maximum accepted upload size in megabytes | `10` |
| `IMAGE_RETENTION_HOURS` | Image-retention setting retained in configuration | `24` |

Example:

```bash
DATABASE_URL=sqlite:///./e_cycle_ai.db uvicorn e_cycle_ai.main:app --host 127.0.0.1 --port 8000
```

Do not commit real secrets or production credentials to the repository.

## API endpoints

Interactive API documentation is available at `http://127.0.0.1:8000/docs` while the server is running.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Serve the web form |
| `GET` | `/health` | Return service health and version information |
| `GET` | `/docs` | Open interactive API documentation |
| `GET` | `/api/v1/device-classes` | List supported device classes |
| `GET` | `/api/v1/device-models/{model_number}` | Look up a catalog model |
| `POST` | `/api/v1/assessments/analyze` | Analyze a photo and condition facts |
| `GET` | `/api/v1/assessments/{assessment_id}` | Retrieve a saved assessment |

The analyze endpoint returns the pathway, Circularity Score, factor scores, explanation, matched model when available, and fair-value estimate fields.

## Core modules

| Area | Responsibility |
| --- | --- |
| Application entry point | Creates the FastAPI app, serves the form, exposes the health check, initialises the database, and logs requests |
| API routes | Validate requests and expose device-class, model-lookup, analyze, and saved-assessment endpoints |
| Classifier interface | Isolates device recognition so the current placeholder can be replaced by a trained model |
| Knowledge base | Provides category-level device knowledge for scoring |
| Decision engine | Calculates factor scores, pathway, Circularity Score, and explanation |
| Model catalog | Stores starter model data and normalizes model-number matching |
| Valuation | Calculates the fair-value estimate and range |
| Database models | Define device classes, profiles, scoring rules, device models, assessments, predictions, and recommendations |
| Seed logic | Creates local tables and seeds required reference data on startup |
| Frontend form | Collects inputs and displays results and errors |

## Database

Local development uses SQLite through SQLAlchemy. The application creates and seeds the local database on startup.

Application tables:

- `device_classes`
- `device_profiles`
- `scoring_rules`
- `device_models`
- `assessments`
- `predictions`
- `recommendations`

Alembic migrations `0001`, `0002`, and `0003` record the schema evolution. For the local classroom demo, start the app and let it initialise the database; do not run migrations against the demo database unless you are deliberately testing the migration chain on a separate database.

## Tests

Activate the virtual environment, then run:

```bash
python -m pytest -q --cov=e_cycle_ai --cov-fail-under=90
```

Expected final-build result:

```text
34 passed
Total coverage: about 96%
```

The suite includes decision-engine unit tests, API integration tests, model-lookup tests, optional-detail tests, and fair-value tests.

## Continuous integration

GitHub Actions is configured to run on pushes and pull requests. The workflow checks compilation, runs the test suite with a coverage gate, and verifies the Alembic migration chain. CI can verify only code that has been pushed to GitHub.

## Cloud deployment on AWS Elastic Beanstalk

AWS deployment files are included for a single-instance Elastic Beanstalk environment:

```text
Procfile
.ebextensions/01-ecycle.config
```

After pushing the final code to GitHub, deploy from the project folder:

```bash
brew install awscli awsebcli
aws configure
eb init -p "Python 3.12 running on 64bit Amazon Linux 2023" e-cycle-ai --region us-east-1
eb create e-cycle-ai-env --single --instance-type t3.micro
eb open
eb health
```

Live classroom URL: http://e-cycle-ai-env.eba-rfwwpjan.us-east-1.elasticbeanstalk.com

Test the public URL, `/health`, `/docs`, model lookup, both demo cases, invalid-file handling, and invalid-number handling. Keep the environment online until grading is complete. After the grade is received, terminate the environment to stop charges:

```bash
eb terminate e-cycle-ai-env
```

Elastic Beanstalk itself has no service fee; the EC2 instance, storage, and public IPv4 address are billed by AWS. A smallest single-instance setup is roughly $12/month before credits. Set a billing budget alert before deploying. SQLite on the instance may reset if the instance is replaced; use Amazon RDS PostgreSQL for production.

A `Dockerfile` is also included as packaging preparation for container deployment. Before a real public launch, add HTTPS, user accounts, a persistent hosted database, monitoring, and abuse controls.

## Security and privacy notes

Current protections include request validation, upload type and size checks, ORM-based database access, safe text rendering in the browser, no stored photos, and no required personal information for the classroom flow.

## Known limits

- no user accounts or per-user ownership;
- classroom HTTP deployment only; production needs HTTPS and a custom domain;
- no trained image recognizer yet;
- a small starter model catalog;
- rule-based rather than live marketplace valuation; and
- SQLite rather than a hosted multi-user database.

## Roadmap

1. Confirm CI on GitHub for the final pushed commit.
2. Add user accounts with hashed passwords, token sessions, and ownership checks.
3. Keep the AWS Elastic Beanstalk classroom deployment online until grading is complete, then move to HTTPS hosting with a hosted database for production.
4. Collect labelled device photos and train/evaluate a real recognizer.
5. Expand the verified model catalog.
6. Connect a maintained pricing source for valuation.
7. Add drop-off locations only from a reliable, maintained source.

## License

No license has been selected for this course project. Do not reuse or redistribute the code outside the course context without the team’s permission.
