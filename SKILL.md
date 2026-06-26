---
name: demand-radar
description: AI-native demand mining from public forums and issue trackers. Use when an agent needs to collect public discussions from Hacker News, V2EX, GitHub Issues, or similar public sources, package evidence into a model-consumable context pack, then analyze productizable pains, demand signals, market opportunities, MVP ideas, validation plans, or daily demand radar reports.
---

# Demand Radar

## Core Workflow

Use this skill to collect evidence, then reason over it with the active model or agent.

1. Build a context pack:

```bash
python3 scripts/demand_radar_context.py build --preset ai-devtools --out ./demand-radar-runs
```

2. Read the generated `analysis_prompt.md`, `context_pack.md`, and `context_pack.json`.

3. Produce the demand radar report with model judgment. Use `references/report_template.md` for structure and `references/analysis_schema.md` for opportunity fields.

## Important Boundary

Treat script output as evidence, not conclusions. The script may filter source noise for context-budget reasons, but it must not be used as the final demand extractor, ranker, or product strategist.

## Commands

Probe sources:

```bash
python3 scripts/demand_radar_context.py probe
```

Build a focused pack:

```bash
python3 scripts/demand_radar_context.py build --preset ai-devtools --pack-limit 90
```

Use only selected sources:

```bash
python3 scripts/demand_radar_context.py build --source hacker_news --source github_issues
```

Add topic terms:

```bash
python3 scripts/demand_radar_context.py build --include-term "code review" --exclude-term giveaway
```

Validate a run:

```bash
python3 scripts/demand_radar_context.py validate --date YYYY-MM-DD --out ./demand-radar-runs
```

## Presets

- `ai-devtools`: default for AI agents, developer tools, docs, workflows, MCP, BYOK, and context management.
- `startup`: founder pain, SMB workflows, pricing, alternatives, acquisition, and operations.
- `consumer`: consumer apps, household workflows, personal productivity, and local services.
- `raw`: minimal filtering for broad exploratory scans.

## Reference Routing

- Read `references/analysis_schema.md` before writing opportunity tables or validation packs.
- Read `references/scoring_rules.md` before ranking opportunities.
- Read `references/source_policy.md` before adding or changing sources.
- Read `references/report_template.md` before producing a final Markdown report.

## Report Rules

- Preserve source links for every important claim.
- Separate direct evidence from model inference.
- Keep quotes short.
- Mark weak opportunities as weak.
- Prefer narrow, testable MVPs over broad trend summaries.
- Propose what to fetch next when evidence is thin.
