# IBM Bob Prompts for NeuroFlow Connect

Never place real patient information in an IBM Bob prompt.

## 1. Understand the repository

> Review this NeuroFlow Connect repository as a senior software engineer. Explain the architecture, data flow, safety boundaries, working features, missing components, and technical risks. Confirm that the current prototype accepts synthetic data only and requires human review. Do not modify files yet. Return a prioritized implementation plan and name the files each change would affect.

## 2. Review the core workflow

> Inspect `src/neuroflow_connect/workflow.py` and its tests. Identify logical errors, unsafe behavior, missing edge cases, and opportunities to simplify the design. The system must not diagnose, interpret EEG recordings, recommend treatment, or process real patient data. Propose changes first and wait for human approval before editing.

## 3. Expand acceptance tests

> Add or improve tests for the NeuroFlow Connect hero workflow. Cover the happy path, missing required information, non-synthetic input, conflicting consent information, unsupported clinical requests, invalid reviewer actions, redacted audit output, and safe fallback behavior. Run the tests and explain every failure before proposing a fix.

## 4. Improve the demonstration

> Design the smallest usable interface for demonstrating NeuroFlow Connect without adding real patient data or overstating IBM integrations. Keep the flow focused on synthetic referral intake, readiness summary, human approval, escalation, and audit evidence. Describe the user experience and implementation plan before changing code.

## 5. Prepare documentation evidence

> Review the README, architecture document, Week 7 progress record, and IBM Bob evidence log. Identify unsupported claims, missing setup instructions, unclear safeguards, and anything a watsonx Challenge reviewer would need to understand the MVP. Propose concise corrections and label all unverified IBM integrations as proposed.

