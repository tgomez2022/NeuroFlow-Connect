# NeuroFlow Connect MVP Architecture

## Hero workflow

**Trigger:** A coordinator receives a synthetic EEG referral.

**Primary user outcome:** The coordinator reaches a documented human-review decision with missing information and conflicts made visible.

**Completion point:** A qualified reviewer approves, edits, rejects, or escalates the readiness package, and the system records a redacted audit event.

## Logical agent contracts

The Week 7 MVP implements these roles as bounded functions. They may become separately orchestrated agents only when a distinct responsibility justifies that complexity.

| Role | Knows | Decides | Does | Returns | Escalates when |
|---|---|---|---|---|---|
| Intake validator | Demo schema and supplied synthetic fields | Whether required demo information is present | Checks fields and normalizes workflow state | Missing-field list | Input is not explicitly synthetic |
| Safety and scope reviewer | Allowed demo scope and prohibited clinical actions | Whether processing must stop | Flags conflicts and unsupported actions | Alerts with rule identifiers | Consent conflicts or clinical decision requests appear |
| Readiness summarizer | Validated, bounded referral fields | No clinical decision | Produces a structured operational summary | Evidence-labeled review package | Evidence is missing or scope is uncertain |
| Human-review coordinator | Review package and reviewer action | Whether the workflow may close | Records approve, edit, reject, or escalate outcome | Reviewed package and minimal audit event | A stopped case receives an attempted approval |

## Current implementation

```text
JSON input
  -> deterministic validation
  -> scope and conflict checks
  -> evidence-labeled readiness package
  -> mandatory human decision
  -> redacted JSONL audit event
```

## Human-review gate

The reviewer sees:

- Workflow status
- Missing fields
- Safety or conflict alerts
- Evidence source and rule identifiers
- Proposed next operational step

The reviewer can approve, request an edit, reject, or escalate. The system blocks approval when a stop condition exists.

## Failure handling

| Failure | Safe behavior |
|---|---|
| Non-synthetic input | Stop and escalate; do not process further |
| Missing required field | Request information and keep human review required |
| Consent conflict | Stop and escalate |
| Unsupported clinical request | Refuse the request and escalate |
| Unknown study type | Mark outside demonstration scope and require review |
| Invalid review decision | Reject the operation with an explicit error |
| External IBM service unavailable | Continue with the deterministic local fallback |

## Proposed IBM mapping

The following mapping remains proposed until access and successful execution are documented:

- IBM Bob: repository explanation, implementation assistance, debugging, tests, and documentation.
- watsonx.ai or an available IBM Granite model: grounded summarization of authorized, de-identified operational text.
- Approved retrieval layer: versioned policies and workflow guidance with citations.
- Available IBM orchestration capability: state transitions and tool coordination.
- Available governance capability: monitoring, evaluation, and traceability.

No foundation model may bypass the human-review gate or perform diagnosis, EEG interpretation, or treatment recommendation.

