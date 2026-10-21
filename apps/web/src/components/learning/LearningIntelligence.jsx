import React from 'react';

export function LearningIntelligence({meta}) {
  const plan = meta?.engine_metadata?.planner;
  if (!plan) return null;
  const label = value => (value || 'Not yet identified').replaceAll('-', ' ').replaceAll('_', ' ').toLowerCase();
  const debug = meta.engine_metadata.debug;
  return <div className="glass-panel insight-panel" aria-label="Learning plan">
    <p><b>Learning goal:</b> {label(plan.target_concept)}</p>
    {plan.focus_concept !== plan.target_concept && <p><b>Current focus:</b> {label(plan.focus_concept)}. Your learning goal remains the same.</p>}
    <p><b>Next action:</b> {label(plan.selected_action)}</p>
    <p>{plan.reason}</p>
    <p>{plan.learner_state_summary}</p>
    {plan.minutes_remaining != null && <p>Reported time available: {plan.minutes_remaining} minutes.</p>}
    <details><summary>What remains uncertain?</summary><p>{plan.evidence_needed}</p><p>One correct answer does not establish mastery. Self-reported familiarity guides teaching without changing your performance record.</p></details>
    {import.meta.env.DEV && debug && <details><summary>Development diagnostics</summary><pre className="diag-json">{JSON.stringify(debug,null,2)}</pre></details>}
  </div>;
}
