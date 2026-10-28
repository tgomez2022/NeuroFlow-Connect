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


if __name__ == "__main__":
    unittest.main()

