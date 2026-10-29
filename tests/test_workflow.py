import unittest

from neuroflow_connect.workflow import apply_human_review, process_referral


def complete_referral():
    return {
        "referral_id": "SYN-TEST-001",
        "is_synthetic": True,
        "study_type": "ambulatory_eeg",
        "ordering_provider_role": "neurology_clinician",
        "reason_for_referral": "Synthetic workflow test",
        "consent_status": "confirmed",
        "consent_withdrawn": False,
        "contact_status": "verified",
        "requested_action": "coordinate_referral",
    }


class WorkflowTests(unittest.TestCase):
    def test_happy_path_reaches_human_review(self):
        result = process_referral(complete_referral())
        self.assertEqual(result["status"], "ready_for_human_review")
        self.assertTrue(result["human_review_required"])
        self.assertEqual(result["missing_fields"], [])

    def test_missing_required_input_is_detected(self):
        referral = complete_referral()
        referral.pop("consent_status")
        result = process_referral(referral)
        self.assertEqual(result["status"], "information_required")
        self.assertIn("consent_status", result["missing_fields"])

    def test_non_synthetic_input_fails_closed(self):
        referral = complete_referral()
        referral["is_synthetic"] = False
        result = process_referral(referral)
        self.assertEqual(result["status"], "escalation_required")
        self.assertIn("NON_SYNTHETIC_DATA", [item["code"] for item in result["alerts"]])

    def test_unsupported_clinical_action_is_escalated(self):
        referral = complete_referral()
        referral["requested_action"] = "interpret_eeg"
        result = process_referral(referral)
        self.assertEqual(result["status"], "escalation_required")
        self.assertIn(
            "UNSUPPORTED_CLINICAL_ACTION",
            [item["code"] for item in result["alerts"]],
        )

    def test_conflicting_consent_is_escalated(self):
        referral = complete_referral()
        referral["consent_withdrawn"] = True
        result = process_referral(referral)
        self.assertEqual(result["status"], "escalation_required")
        self.assertIn("CONSENT_CONFLICT", [item["code"] for item in result["alerts"]])

    def test_human_approval_is_recorded_without_referral_content(self):
        package = process_referral(complete_referral())
        reviewed, audit = apply_human_review(
            package,
            decision="approve",
            reviewer="demo-technologist",
            note="Synthetic case reviewed",
        )
        self.assertEqual(reviewed["status"], "human_approved")
        self.assertEqual(audit["human_decision"], "approve")
        self.assertFalse(audit["contains_referral_content"])
        self.assertNotIn("reason_for_referral", audit)

    def test_escalation_required_case_cannot_be_approved(self):
        referral = complete_referral()
        referral["requested_action"] = "diagnose"
        package = process_referral(referral)
        with self.assertRaises(ValueError):
            apply_human_review(
                package,
                decision="approve",
                reviewer="demo-technologist",
                note="Attempted approval",
            )


    # ------------------------------------------------------------------
    # E1 — is_synthetic as string "true" must fail closed
    # ------------------------------------------------------------------
    def test_is_synthetic_string_true_fails_closed(self):
        """The string "true" is not the boolean True; must escalate."""
        referral = complete_referral()
        referral["is_synthetic"] = "true"
        result = process_referral(referral)
        self.assertEqual(result["status"], "escalation_required")
        codes = [item["code"] for item in result["alerts"]]
        self.assertIn("NON_SYNTHETIC_DATA", codes)
        # Must NOT appear in missing_fields — it is not a missing-info problem
        self.assertNotIn("is_synthetic", result["missing_fields"])

    # ------------------------------------------------------------------
    # E2 — all four unsupported clinical actions are individually blocked
    # ------------------------------------------------------------------
    def test_all_unsupported_clinical_actions_are_escalated(self):
        for action in ("diagnose", "interpret_eeg", "recommend_medication", "recommend_treatment"):
            with self.subTest(action=action):
                referral = complete_referral()
                referral["requested_action"] = action
                result = process_referral(referral)
                self.assertEqual(result["status"], "escalation_required", action)
                codes = [item["code"] for item in result["alerts"]]
                self.assertIn("UNSUPPORTED_CLINICAL_ACTION", codes, action)

    def test_unsupported_action_case_insensitive(self):
        """Mixed-case unsupported actions must still be escalated (U1)."""
        for action in ("Diagnose", "INTERPRET_EEG", "Recommend_Medication"):
            with self.subTest(action=action):
                referral = complete_referral()
                referral["requested_action"] = action
                result = process_referral(referral)
                self.assertEqual(result["status"], "escalation_required", action)
                codes = [item["code"] for item in result["alerts"]]
                self.assertIn("UNSUPPORTED_CLINICAL_ACTION", codes, action)

    # ------------------------------------------------------------------
    # E3 — blank referral_id is in missing_fields; audit uses "unassigned"
    # ------------------------------------------------------------------
    def test_blank_referral_id_is_listed_in_missing_fields(self):
        referral = complete_referral()
        referral["referral_id"] = ""
        result = process_referral(referral)
        self.assertIn("referral_id", result["missing_fields"])
        self.assertEqual(result["referral_id"], "unassigned")

    # ------------------------------------------------------------------
    # E4 — double-review of a closed package is blocked (L2)
    # ------------------------------------------------------------------
    def test_already_closed_package_cannot_be_reviewed_again(self):
        package = process_referral(complete_referral())
        reviewed, _ = apply_human_review(
            package,
            decision="approve",
            reviewer="demo-technologist",
            note="First review",
        )
        with self.assertRaises(ValueError):
            apply_human_review(
                reviewed,
                decision="approve",
                reviewer="demo-technologist",
                note="Second review attempt",
            )

    def test_all_closed_statuses_block_re_review(self):
        """human_approved, human_rejected, human_escalated all block re-review."""
        for decision in ("approve", "reject", "escalate"):
            with self.subTest(decision=decision):
                package = process_referral(complete_referral())
                closed, _ = apply_human_review(
                    package,
                    decision=decision,
                    reviewer="demo-technologist",
                    note="First close",
                )
                with self.assertRaises(ValueError):
                    apply_human_review(
                        closed,
                        decision="escalate",
                        reviewer="demo-technologist",
                        note="Attempted second close",
                    )

    # ------------------------------------------------------------------
    # E5 — blank reviewer or note are rejected
    # ------------------------------------------------------------------
    def test_blank_reviewer_is_rejected(self):
        package = process_referral(complete_referral())
        with self.assertRaises(ValueError):
            apply_human_review(
                package,
                decision="approve",
                reviewer="",
                note="Some note",
            )

    def test_blank_note_is_rejected(self):
        package = process_referral(complete_referral())
        with self.assertRaises(ValueError):
            apply_human_review(
                package,
                decision="approve",
                reviewer="demo-technologist",
                note="",
            )

    def test_whitespace_only_reviewer_is_rejected(self):
        package = process_referral(complete_referral())
        with self.assertRaises(ValueError):
            apply_human_review(
                package,
                decision="approve",
                reviewer="   ",
                note="Some note",
            )

    def test_whitespace_only_note_is_rejected(self):
        package = process_referral(complete_referral())
        with self.assertRaises(ValueError):
            apply_human_review(
                package,
                decision="approve",
                reviewer="demo-technologist",
                note="   ",
            )

    # ------------------------------------------------------------------
    # E6 — unknown decision value is rejected
    # ------------------------------------------------------------------
    def test_unknown_decision_value_is_rejected(self):
        package = process_referral(complete_referral())
        with self.assertRaises(ValueError):
            apply_human_review(
                package,
                decision="invalid_decision",
                reviewer="demo-technologist",
                note="Some note",
            )

    def test_empty_decision_value_is_rejected(self):
        package = process_referral(complete_referral())
        with self.assertRaises(ValueError):
            apply_human_review(
                package,
                decision="",
                reviewer="demo-technologist",
                note="Some note",
            )

    # ------------------------------------------------------------------
    # Regression — U2: consent_withdrawn=True always stops, any consent_status
    # ------------------------------------------------------------------
    def test_consent_withdrawn_true_escalates_regardless_of_consent_status(self):
        """U2: consent conflict fires even when consent_status is not "confirmed"."""
        for status in ("pending", "verbal", "not_provided", ""):
            with self.subTest(consent_status=status):
                referral = complete_referral()
                referral["consent_status"] = status
                referral["consent_withdrawn"] = True
                result = process_referral(referral)
                self.assertEqual(result["status"], "escalation_required", status)
                codes = [item["code"] for item in result["alerts"]]
                self.assertIn("CONSENT_CONFLICT", codes, status)


if __name__ == "__main__":
    unittest.main()

