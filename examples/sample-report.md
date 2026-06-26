# Demand Radar - Sample

## Executive Summary

- Sources reviewed: Hacker News, V2EX, GitHub Issues.
- Evidence items analyzed: 90 curated evidence items.
- Strong opportunities: agent runtime reliability, provider resilience, AI-native docs and context packaging.
- Weak or discarded themes: broad AI career anxiety, one-off product complaints, lifestyle forum posts.

## Top Opportunities

### 1. Agent Runtime Reliability Inspector

Target user: teams building coding agents, tool-using agents, or internal AI developer platforms.

Scenario: an agent workflow becomes unreliable because tool loading, context pressure, subagents, hooks, or session continuity behave differently than expected.

Core pain: developers cannot easily inspect what context and tools the model actually saw when an agent failed.

Evidence:
- GitHub issue about prompt/bootstrap size causing tool dispatch failures.
- GitHub issue requesting eager tool loading to avoid deferred-tool friction.
- Forum discussion asking why LLM harnesses do not expose middleware hooks.

MVP: a CLI that reads agent config, prompt files, logs, and tool schemas, then emits a context/tool reliability report.

Validation plan: run the inspector on five real agent projects and measure whether it identifies at least three actionable fixes.

Confidence: high.

### 2. AI-Native Docs Pack Generator

Target user: maintainers of devtools, SDKs, and open-source projects.

Scenario: users ask coding agents to work with a project, but docs are not available in clean markdown, `llms.txt`, or a compact docs map.

Core pain: agent performance depends on clean project context, but most docs are optimized only for humans.

MVP: a docs-to-agent-pack generator that emits docs maps, compact markdown bundles, and context budget reports.

Confidence: high.
