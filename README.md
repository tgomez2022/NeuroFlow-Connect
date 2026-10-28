# NeuroFlow Connect

NeuroFlow Connect is a human-supervised AI workflow prototype for coordinating the EEG referral journey. It helps a neurodiagnostic coordinator or technologist identify missing referral information, surface conflicts, prepare a structured readiness summary, and route the case to a qualified human reviewer.

> **Prototype boundary:** NeuroFlow Connect is decision support, not a medical device. It does not diagnose patients, interpret EEG recordings, recommend treatment, or replace clinical judgment. The repository accepts synthetic demonstration data only.

## Week 7 MVP

The current MVP demonstrates one complete workflow:

1. Accept a synthetic EEG referral.
2. Validate demo-required fields.
3. Detect missing information, conflicts, and unsupported clinical requests.
4. Generate an evidence-labeled readiness summary.
5. Require a human approve, edit, reject, or escalate decision.
6. Record a minimal audit event without storing the referral contents.

```mermaid
flowchart TD
    A["Synthetic EEG referral"] --> B["Intake validation"]
    B --> C["Conflict and scope checks"]
    C --> D["Readiness summary"]
    D --> E["Human review gate"]
    E --> F["Approved or escalated outcome"]
    F --> G["Minimal audit event"]
```

## Quick start

Requirements: Python 3.11 or later.

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
neuroflow-connect examples/synthetic_referral_complete.json \
  --decision approve \
  --reviewer demo-technologist \
  --note "Synthetic case reviewed for the Week 7 demonstration"
```

The CLI prints the readiness summary and writes a redacted event to `audit.jsonl`. The audit event contains workflow metadata only; it does not contain referral text or patient details.

## Safe test cases

- `examples/synthetic_referral_complete.json`: reaches the human-review gate.
- `examples/synthetic_referral_missing_info.json`: demonstrates missing-field handling.

Do not add real names, dates of birth, medical record numbers, recordings, reports, or other protected health information.

## Repository map

```text
src/neuroflow_connect/     MVP workflow and command-line demo
tests/                     Acceptance tests
examples/                  Synthetic demonstration referrals
docs/ARCHITECTURE.md       Agent responsibilities and failure handling
docs/IBM_BOB_LOG.md        Required IBM Bob evidence template
docs/WEEK_7_PROGRESS.md    Weekly build-and-test record
BOB_PROMPTS.md             Paste-ready IBM Bob prompts
```

## IBM technology status

- **Confirmed:** IBM Bob is required by the cohort for development support.
- **Proposed, not yet verified:** watsonx.ai or an available IBM Granite model for grounded summarization; an approved retrieval layer for versioned guidance; IBM orchestration and governance capabilities available in the participant environment.
- **Working fallback:** the deterministic local workflow in this repository preserves the complete demo when cloud access is unavailable.

No README claim should be changed from *proposed* to *working* until the integration runs successfully and the evidence is documented.

## Acceptance criteria

- Complete synthetic input reaches human review.
- Missing information is identified.
- Conflicting consent information forces escalation.
- Requests for diagnosis, EEG interpretation, or treatment advice are refused and escalated.
- Every consequential outcome requires a named human reviewer.
- Audit events exclude referral content and patient details.
- Tests run without external credentials.

## Project status

Week 7 foundation: local MVP scaffold complete. The next milestone is a usable interface and a verified IBM integration, if access is available.

