# Demand Radar

[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

AI-native demand mining from public discussions.

Demand Radar collects public conversations from Hacker News, V2EX, and GitHub Issues, then turns them into a model-consumable evidence pack. The script handles collection, cleanup, deduplication, and context curation. Your agent handles interpretation, clustering, scoring, and product strategy.

## What It Produces

```text
demand-radar-runs/YYYY-MM-DD/
  raw.jsonl
  context_pack.json
  context_pack.md
  analysis_prompt.md
  run_summary.json
```

## Quick Start

Probe sources:

```bash
python3 scripts/demand_radar_context.py probe
```

Build a focused context pack:

```bash
python3 scripts/demand_radar_context.py build --preset ai-devtools --out ./demand-radar-runs
```

Validate output:

```bash
python3 scripts/demand_radar_context.py validate --date "$(date +%F)" --out ./demand-radar-runs
```

Then ask your agent to read:

```text
demand-radar-runs/YYYY-MM-DD/analysis_prompt.md
demand-radar-runs/YYYY-MM-DD/context_pack.md
demand-radar-runs/YYYY-MM-DD/context_pack.json
```

## Presets

- `ai-devtools`: AI agents, developer tools, docs, workflows, MCP, BYOK, context management.
- `startup`: founder pain, SMB workflows, pricing, alternatives, acquisition, operations.
- `consumer`: consumer apps, household workflows, personal productivity, local services.
- `raw`: minimal filtering for broad exploratory scans.

## Examples

See [examples/sample-report.md](examples/sample-report.md) for the intended report shape.

## Skill Files

```text
SKILL.md                 # Agent-facing workflow
scripts/                 # Deterministic collection and context-pack generation
references/              # Analysis schema, scoring rules, source policy, report template
examples/                # Example outputs
```

## Boundaries

- Use public, low-friction sources.
- Preserve source links and metadata.
- Treat context selection as evidence curation, not final demand scoring.
- Do not scrape private or login-gated content.
- Keep quotes short and rely on links for source traceability.

## License

MIT. See [LICENSE](LICENSE).
