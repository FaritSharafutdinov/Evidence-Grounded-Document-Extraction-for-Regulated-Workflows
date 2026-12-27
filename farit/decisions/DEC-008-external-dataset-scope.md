# DEC-008 — TAC and ConditionalQA for the external diagnostic follow-up

Date: 2026-11-03. Status: approved by Farit in this chat.

## Context

The supervisor requested a bounded search for reviewed datasets outside chemistry while retaining SDS as the main setting. TASK-032/035 verified three candidates. Subsequent discussion distinguished native task fit from evidence of a residual problem and separated MultiHiertt's arithmetic objective from our current focus.

## Decision

Farit explicitly selected TAC ADR and ConditionalQA for the next diagnostic work and excluded MultiHiertt from this follow-up. An English report will describe these two datasets and proposed evaluation, for Farit's review before any external sending.

## Consequences

- SDS remains the main experimental setting and its model configuration is unchanged.
- TAC contributes native occurrence/modifier attachment and qualification; ConditionalQA contributes scenario-conditioned answers and unresolved conditions.
- This selects datasets to try, not a new architecture, final thesis direction, or established cross-domain performance result.
- Further comparisons need simple baselines, explicit adapters, controlled budgets and independent evaluation choices. Previously inspected examples remain development material.
- Historical three-candidate reports remain intact as a scoping record. The external deliverable covers the selected pair only.
- No external message, publication or compute purchase is authorized by this decision.
