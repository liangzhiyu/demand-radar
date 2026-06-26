# Scoring Rules

Score opportunities with model judgment.

## Dimensions

- `pain_intensity` 0-10: urgency, frustration, business impact, repeated failed attempts.
- `frequency` 0-10: repeated evidence across posts, comments, issues, or sources.
- `budget_signal` 0-10: explicit paid intent, business workflow, team adoption, or costly workaround.
- `mvp_fit` 0-10: can be tested in 1-2 weeks with a narrow surface.
- `distribution_fit` 0-10: reachable audience and obvious channel.
- `competition_gap` 0-10: existing products miss the specific workflow.

## Priority Formula

```text
priority = pain_intensity * 0.25
         + frequency * 0.20
         + budget_signal * 0.20
         + mvp_fit * 0.15
         + distribution_fit * 0.10
         + competition_gap * 0.10
```

Then adjust qualitatively:

- Down-rank vague trends without a clear buyer or workflow.
- Down-rank one-off complaints unless the impact is severe.
- Up-rank repeated unmet workflows with concrete current workarounds.
- Up-rank opportunities where a narrow MVP can collect real usage quickly.
