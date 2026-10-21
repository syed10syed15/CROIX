# Mode policies — 3.3

All three engines delegate to the shared typed planner and action executor. They retain the original engine entry points and session state, while replacing the rigid phase-to-response switches. The selected action and available alternatives are persisted every turn. The model may rank safe alternatives only inside the planner's constraints.

| Mode | Implemented behavior | Scope / limitation |
|---|---|---|
| Curious | Explicit why request prompts conceptual instruction; repeated groups for distribution; explanation and concrete evidence; targeted repair; fresh independent application and requested harder challenge | Repeated-group conceptual rubric is narrow. Other why explanations use a model content contract; general prose semantics are ungraded |
| Exam | Explicit test-first linear-equation request starts a short three-item contrast; separate equation isolation and distribution evidence; revision targets demonstrated error; reported minutes affect repair/summary; requested fresh retest | This is a limited blueprint, not comprehensive exam diagnosis. Stated minutes persist but are not a countdown or a validated duration prediction |
| Rescue | Distress is context. Small arithmetic boundary questions avoid assuming zero foundations. Checked arithmetic allows a box-to-variable bridge; inverse-operation confusion gets targeted guidance | The explicit boundary bridge targets basic linear equations. Broad curriculum prerequisite search and personalized cognitive-load estimation remain open |

The active target remains unchanged during ordinary answers, repairs, reviews and prerequisite checks. `focus_concept` can identify a demonstrated subskill gap. The UI displays both when they differ. Unknown prerequisites are never converted into failures just because the graph contains an edge.

A request for a hint keeps the pending problem and increases recorded assistance. A replacement problem supersedes old pending attempts without negative evidence. Unsupported answers remain uncertain. A correct answer with a verified incorrect intermediate step does not earn positive evidence for the overall task.

The Curious assessment budget limits unsolicited drilling. After that budget, teaching continues; explicit requests for a test or challenge can still obtain a fresh verified exercise. Bank exhaustion uses generation where supported, otherwise instruction with no grading. No active mode returns the old `coverage_limit` dead end.

The Action enum contains extension vocabulary as well as currently selected actions. `INCREASE_DIFFICULTY`, `ADVANCE_CONCEPT`, `ASK_CLARIFICATION` and `USE_MULTIMODAL_ANALYSIS` are not autonomous planner branches in this version: challenge difficulty, routing clarification, future-goal recommendations and user-triggered uploads implement their respective present behavior outside those enum selections. Do not treat enum membership as completed intelligence.

Operational thresholds and priorities are rule-based and uncalibrated. These policies require educator review and comparative learner evidence before claims of optimality or effectiveness.
