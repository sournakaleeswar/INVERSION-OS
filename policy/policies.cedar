// INVERSION-OS Authorization & Safety Policies (AWS Cedar)
// Default posture: fail-closed (deny unless explicitly permitted and not forbidden).

// 1. Operators may publish advisory bundles only when telemetry is fresh and evidence is complete.
permit(
    principal in Role::"operator",
    action == Action::"publish_advisory",
    resource is Corridor
)
when {
    context.data_age_minutes <= context.max_age_minutes &&
    context.evidence_ratio >= context.min_evidence_ratio
};

// 2. Supervisors may approve high-risk escalations after human review.
permit(
    principal in Role::"supervisor",
    action == Action::"approve_escalation",
    resource is Corridor
)
when {
    context.human_approved == true &&
    context.data_age_minutes <= context.max_age_minutes
};

// 3. Hard FORBID: stale telemetry can never be published or escalated automatically.
forbid(
    principal,
    action,
    resource
)
when {
    context.data_age_minutes > context.max_age_minutes
};

// 4. Hard FORBID: high-risk advisories (>= 65) require explicit human approval before publishing.
forbid(
    principal,
    action == Action::"publish_advisory",
    resource
)
when {
    context.composite_risk_score >= 65 &&
    context.human_approved == false
};
