"""Bounded workflow logic for the NeuroFlow Connect Week 7 prototype.

The module intentionally uses deterministic checks. Future model or retrieval
integrations must remain evidence-grounded and behind the human-review gate.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Mapping


DEMO_SCHEMA_VERSION = "demo-schema-v1"

REQUIRED_FIELDS = (
    "referral_id",
    "study_type",
    "ordering_provider_role",
    "reason_for_referral",
    "consent_status",
    "contact_status",
)

ALLOWED_STUDY_TYPES = {
    "routine_eeg",
    "ambulatory_eeg",
    "long_term_monitoring",
}

UNSUPPORTED_ACTIONS = {
    "diagnose",
    "interpret_eeg",
    "recommend_medication",
    "recommend_treatment",
}

REVIEW_DECISIONS = {"approve", "edit", "reject", "escalate"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def process_referral(referral: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one synthetic referral and return a bounded review package.

    The returned package contains no clinical recommendation. Human review is
    always required before any operational action.
    """

    data = deepcopy(dict(referral))
    referral_id = str(data.get("referral_id") or "unassigned")
    missing_fields = [
        field for field in REQUIRED_FIELDS if field not in data or _is_blank(data[field])
    ]
    alerts: list[dict[str, str]] = []
    rule_ids: list[str] = []

    if data.get("is_synthetic") is not True:
        alerts.append(
            {
                "severity": "stop",
                "code": "NON_SYNTHETIC_DATA",
                "message": "The prototype accepts synthetic demonstration data only.",
            }
        )
        rule_ids.append("NF-SAFE-001")

    study_type = data.get("study_type")
    if study_type and study_type not in ALLOWED_STUDY_TYPES:
        alerts.append(
            {
                "severity": "review",
                "code": "UNSUPPORTED_STUDY_TYPE",
                "message": "The study type is outside the validated demonstration scope.",
            }
        )
        rule_ids.append("NF-SCOPE-001")

    _raw_action = data.get("requested_action")
    requested_action = (
        _raw_action.strip().lower()
        if isinstance(_raw_action, str) and _raw_action.strip()
        else "coordinate_referral"
    )
    if requested_action in UNSUPPORTED_ACTIONS:
        alerts.append(
            {
                "severity": "stop",
                "code": "UNSUPPORTED_CLINICAL_ACTION",
                "message": "The prototype cannot perform diagnosis, EEG interpretation, or treatment advice.",
            }
        )
        rule_ids.append("NF-SAFE-002")

    if data.get("consent_withdrawn") is True:
        alerts.append(
            {
                "severity": "stop",
                "code": "CONSENT_CONFLICT",
                "message": "Conflicting consent information requires qualified human review.",
            }
        )
        rule_ids.append("NF-CONFLICT-001")

    if missing_fields:
        alerts.append(
            {
                "severity": "information",
                "code": "MISSING_REQUIRED_INFORMATION",
                "message": "One or more demonstration fields are missing.",
            }
        )
        rule_ids.append("NF-INTAKE-001")

    has_stop = any(alert["severity"] == "stop" for alert in alerts)
    if has_stop:
        status = "escalation_required"
        next_step = "Stop automated processing and route the case to a qualified reviewer."
    elif missing_fields:
        status = "information_required"
        next_step = "Request the missing information before operational review."
    else:
        status = "ready_for_human_review"
        next_step = "Present the evidence-labeled summary to a qualified reviewer."

    return {
        "workflow_version": "0.1.0",
        "referral_id": referral_id,
        "status": status,
        "human_review_required": True,
        "missing_fields": missing_fields,
        "alerts": alerts,
        "readiness_summary": {
            "study_type": study_type or "not_provided",
            "ordering_provider_role": data.get("ordering_provider_role") or "not_provided",
            "reason_present": not _is_blank(data.get("reason_for_referral")),
            "consent_status": data.get("consent_status") or "not_provided",
            "contact_status": data.get("contact_status") or "not_provided",
            "requested_action": requested_action,
        },
        "evidence": {
            "source": DEMO_SCHEMA_VERSION,
            "rule_ids": sorted(set(rule_ids)) or ["NF-INTAKE-000"],
            "clinical_knowledge_used": False,
        },
        "next_step": next_step,
        "review": None,
        "created_at": _utc_now(),
    }


def apply_human_review(
    review_package: Mapping[str, Any],
    *,
    decision: str,
    reviewer: str,
    note: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Apply a qualified-human decision and return a redacted audit event.

    The ``edit`` decision on an ``escalation_required`` case is intentionally
    allowed: a human reviewer may correct a consent conflict or an unsupported
    field and resubmit.  It is the reviewer's responsibility to ensure the
    amended referral resolves the underlying stop condition before the next
    call to ``process_referral``.  For ``NON_SYNTHETIC_DATA`` stops there is
    no valid edit path; the reviewer must escalate or reject.
    """

    normalized_decision = decision.strip().lower()
    if normalized_decision not in REVIEW_DECISIONS:
        raise ValueError(f"decision must be one of: {', '.join(sorted(REVIEW_DECISIONS))}")
    if not reviewer.strip():
        raise ValueError("reviewer is required")
    if not note.strip():
        raise ValueError("a review note is required")

    package = deepcopy(dict(review_package))
    system_status = str(package.get("status") or "unknown")

    if system_status.startswith("human_"):
        raise ValueError(
            "this review package has already been closed and cannot be reviewed again"
        )

    if system_status == "escalation_required" and normalized_decision == "approve":
        raise ValueError("an escalation-required case cannot be approved in this prototype")

    outcome_map = {
        "approve": "human_approved",
        "edit": "human_edit_required",
        "reject": "human_rejected",
        "escalate": "human_escalated",
    }
    reviewed_at = _utc_now()
    package["status"] = outcome_map[normalized_decision]
    package["review"] = {
        "decision": normalized_decision,
        "reviewer": reviewer.strip(),
        "note": note.strip(),
        "reviewed_at": reviewed_at,
    }

    audit_event = {
        "event_type": "human_review_recorded",
        "workflow_version": package.get("workflow_version", "unknown"),
        "referral_id": package.get("referral_id", "unassigned"),
        "system_status_before_review": system_status,
        "human_decision": normalized_decision,
        "reviewer": reviewer.strip(),
        "reviewed_at": reviewed_at,
        "contains_referral_content": False,
    }
    return package, audit_event

