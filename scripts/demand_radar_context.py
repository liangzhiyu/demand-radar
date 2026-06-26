#!/usr/bin/env python3
"""Build AI-native context packs for demand mining.

The collector fetches public items, performs mechanical cleanup, curates context
budget, and writes evidence for a model to analyze. It intentionally does not
produce final demand conclusions.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


USER_AGENT = "demand-radar-skill/0.2 (+https://github.com/)"
HN_BASE = "https://hacker-news.firebaseio.com/v0"
HN_ITEM_URL = "https://news.ycombinator.com/item?id={item_id}"
V2EX_ENDPOINTS = {
    "hot": "https://www.v2ex.com/api/topics/hot.json",
    "latest": "https://www.v2ex.com/api/topics/latest.json",
}
GITHUB_SEARCH_URL = "https://api.github.com/search/issues"
SPACE_RE = re.compile(r"\s+")
TAG_RE = re.compile(r"<[^>]+>")

PRESETS: Dict[str, Dict[str, List[str]]] = {
    "ai-devtools": {
        "include": [
            "ai",
            "agent",
            "agents",
            "llm",
            "claude",
            "codex",
            "cursor",
            "openai",
            "anthropic",
            "mcp",
            "tool",
            "workflow",
            "automation",
            "docs",
            "documentation",
            "code review",
            "developer",
            "vscode",
            "byok",
            "copilot",
            "context",
            "memory",
            "subagent",
            "hook",
            "middleware",
            "api",
            "sdk",
            "cli",
            "prompt",
            "model",
            "github",
            "devtool",
            "人工智能",
            "开发",
            "程序员",
            "编程",
            "自动化",
            "文档",
            "模型",
            "工具",
        ],
        "exclude": [
            "情感",
            "婚",
            "武器",
            "奥数",
            "房贷",
            "车企",
            "油烟",
            "签到",
            "蚊子",
            "福利",
            "激活码",
            "限免",
            "派送",
            "中奖",
            "hive advisory",
            "dependency dashboard",
            "daily status report",
            "general discussion issue",
            "top features/issues by votes",
        ],
        "github_queries": [
            '"feature request" ai agent',
            '"feature request" workflow automation',
            '"BYOK" developer tool',
            '"llms.txt" documentation',
            '"context management" agent',
            '"code review" ai',
            '"MCP" agent',
        ],
    },
    "startup": {
        "include": [
            "alternative",
            "recommend",
            "pricing",
            "expensive",
            "workflow",
            "manual",
            "spreadsheet",
            "small business",
            "founder",
            "customer",
            "growth",
            "sales",
            "operations",
            "求推荐",
            "有没有",
            "替代",
            "付费",
            "创业",
            "获客",
            "效率",
        ],
        "exclude": ["giveaway", "free code", "activation code", "hive advisory", "dependency dashboard", "招聘", "相亲", "福利", "激活码", "限免"],
        "github_queries": [
            '"feature request" workflow',
            '"alternative to" SaaS',
            '"pain point" startup',
            '"manual process" automation',
            '"expensive" accounting',
        ],
    },
    "consumer": {
        "include": [
            "app",
            "recommend",
            "alternative",
            "habit",
            "household",
            "family",
            "personal",
            "mobile",
            "photo",
            "search",
            "求推荐",
            "有没有",
            "家庭",
            "生活",
            "记录",
            "省钱",
            "效率",
        ],
        "exclude": ["politics", "war"],
        "github_queries": [
            '"feature request" mobile app',
            '"alternative to" personal productivity',
            '"household" app',
            '"recommendation" app',
        ],
    },
    "raw": {
        "include": [],
        "exclude": [],
        "github_queries": [
            '"feature request"',
            '"alternative to"',
            '"pain point"',
            '"workflow"',
        ],
    },
}

DEMAND_CONTEXT_TERMS = [
    "feature request",
    "alternative",
    "recommend",
    "how do people",
    "what tools",
    "pain point",
    "manual",
    "workflow",
    "pricing",
    "expensive",
    "blocked",
    "does anyone",
    "求推荐",
    "有没有",
    "替代",
    "怎么解决",
    "太贵",
    "手动",
    "痛点",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an AI-native demand radar context pack.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    probe_parser = subparsers.add_parser("probe", help="Probe public sources.")
    add_source_args(probe_parser)

    build_parser = subparsers.add_parser("build", help="Fetch sources and build a context pack.")
    add_source_args(build_parser)
    build_parser.add_argument("--date", default=date.today().isoformat(), help="Run date in YYYY-MM-DD format.")
    build_parser.add_argument("--out", default="./demand-radar-runs", help="Output directory.")
    build_parser.add_argument("--skip-fetch", action="store_true", help="Reuse raw.jsonl for the given date.")
    build_parser.add_argument("--pack-limit", type=int, default=90, help="Maximum evidence items in the pack.")
    build_parser.add_argument("--per-source-floor", type=int, default=8, help="Minimum items to keep per active source when available.")
    build_parser.add_argument("--min-context-score", type=float, default=2.0, help="Drop weakly matched items below this score unless preset=raw.")

    validate_parser = subparsers.add_parser("validate", help="Validate generated context pack shape.")
    validate_parser.add_argument("--date", default=date.today().isoformat(), help="Run date in YYYY-MM-DD format.")
    validate_parser.add_argument("--out", default="./demand-radar-runs", help="Output directory.")

    args = parser.parse_args()
    if args.command == "probe":
        result = probe_sources(args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(0 if all(row["ok"] for row in result["sources"]) else 1)
    if args.command == "build":
        result = build_context_pack(args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == "validate":
        result = validate_pack(Path(args.out), args.date)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(0 if result["ok"] else 1)


def add_source_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--preset", choices=sorted(PRESETS), default="ai-devtools", help="Context curation preset.")
    parser.add_argument(
        "--source",
        action="append",
        choices=["hacker_news", "v2ex", "github_issues"],
        help="Source to include. Repeatable. Defaults to all sources.",
    )
    parser.add_argument("--include-term", action="append", default=[], help="Additional context curation term.")
    parser.add_argument("--exclude-term", action="append", default=[], help="Additional noise term.")
    parser.add_argument("--hn-limit", type=int, default=30, help="Hacker News item limit.")
    parser.add_argument("--hn-comments", type=int, default=2, help="Top-level HN comments per story.")
    parser.add_argument("--v2ex-limit", type=int, default=40, help="V2EX item limit.")
    parser.add_argument("--github-limit", type=int, default=60, help="GitHub issue limit.")
    parser.add_argument("--github-query", action="append", dest="github_queries", help="GitHub issue search query. Repeatable.")


def probe_sources(args: argparse.Namespace) -> Dict[str, Any]:
    probes = []
    for name, fn in source_fetchers(args, probe=True):
        started = time.time()
        try:
            items = fn()
            probes.append({"source_name": name, "ok": True, "items": len(items), "elapsed_ms": elapsed_ms(started)})
        except Exception as exc:
            probes.append({"source_name": name, "ok": False, "items": 0, "elapsed_ms": elapsed_ms(started), "error": str(exc)})
    return {"generated_at": utc_now(), "preset": args.preset, "sources": probes}


def build_context_pack(args: argparse.Namespace) -> Dict[str, Any]:
    run_dir = Path(args.out).expanduser().resolve() / args.date
    run_dir.mkdir(parents=True, exist_ok=True)
    raw_path = run_dir / "raw.jsonl"

    if args.skip_fetch:
        raw_items = read_jsonl(raw_path)
        source_stats = count_sources(raw_items)
    else:
        raw_items, source_stats = fetch_all(args)
        write_jsonl(raw_path, raw_items)

    curation = curation_config(args)
    clean_items, clean_stats = clean_for_context(raw_items, curation, args)
    pack_items, selection_stats = select_pack_items(clean_items, args.pack_limit, args.per_source_floor)
    context = {
        "pack_version": "demand-radar-context-v2",
        "ai_native": True,
        "generated_at": utc_now(),
        "run_date": args.date,
        "preset": args.preset,
        "sources": active_sources(args),
        "source_stats": source_stats,
        "clean_stats": clean_stats,
        "selection_stats": selection_stats,
        "curation": {
            "include_terms": curation["include_terms"],
            "exclude_terms": curation["exclude_terms"],
            "min_context_score": None if args.preset == "raw" else args.min_context_score,
        },
        "analysis_boundary": (
            "This file contains curated evidence only. Demand extraction, clustering, scoring, "
            "and product recommendations must be performed by the consuming model."
        ),
        "items": pack_items,
    }

    context_json_path = run_dir / "context_pack.json"
    context_md_path = run_dir / "context_pack.md"
    prompt_path = run_dir / "analysis_prompt.md"
    summary_path = run_dir / "run_summary.json"
    write_json(context_json_path, context)
    context_md_path.write_text(render_context_markdown(context), encoding="utf-8")
    prompt_path.write_text(render_analysis_prompt(context_md_path, context_json_path, args.preset), encoding="utf-8")
    summary = {
        "ok": True,
        "run_dir": str(run_dir),
        "raw_path": str(raw_path),
        "context_pack_json": str(context_json_path),
        "context_pack_md": str(context_md_path),
        "analysis_prompt": str(prompt_path),
        "preset": args.preset,
        "source_stats": source_stats,
        "clean_stats": clean_stats,
        "selection_stats": selection_stats,
        "pack_item_count": len(pack_items),
    }
    write_json(summary_path, summary)
    return summary


def validate_pack(out_dir: Path, run_date: str) -> Dict[str, Any]:
    run_dir = out_dir.expanduser().resolve() / run_date
    required = ["raw.jsonl", "context_pack.json", "context_pack.md", "analysis_prompt.md", "run_summary.json"]
    missing = [name for name in required if not (run_dir / name).exists()]
    errors = []
    context: Dict[str, Any] = {}
    if not missing:
        try:
            context = json.loads((run_dir / "context_pack.json").read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"context_pack.json is not valid JSON: {exc}")
    if context:
        if context.get("ai_native") is not True:
            errors.append("context_pack.json must set ai_native=true")
        if not context.get("analysis_boundary"):
            errors.append("analysis_boundary is missing")
        if len(context.get("items") or []) < 5:
            errors.append("context pack has fewer than 5 evidence items")
        bad_items = [
            item.get("id", "<missing>")
            for item in context.get("items", [])
            if not item.get("url") or not item.get("title") or not item.get("content_excerpt") or not item.get("context_selection")
        ]
        if bad_items:
            errors.append(f"items missing url/title/content_excerpt/context_selection: {bad_items[:5]}")
    return {"ok": not missing and not errors, "run_dir": str(run_dir), "missing": missing, "errors": errors}


def source_fetchers(args: argparse.Namespace, probe: bool = False) -> List[Tuple[str, Any]]:
    hn_limit = min(args.hn_limit, 5) if probe else args.hn_limit
    v2ex_limit = min(args.v2ex_limit, 5) if probe else args.v2ex_limit
    github_limit = min(args.github_limit, 5) if probe else args.github_limit
    fetchers = {
        "hacker_news": lambda: fetch_hacker_news(hn_limit, 0 if probe else args.hn_comments),
        "v2ex": lambda: fetch_v2ex(v2ex_limit),
        "github_issues": lambda: fetch_github_issues(github_limit, github_queries(args)),
    }
    return [(name, fetchers[name]) for name in active_sources(args)]


def active_sources(args: argparse.Namespace) -> List[str]:
    return args.source or ["hacker_news", "v2ex", "github_issues"]


def curation_config(args: argparse.Namespace) -> Dict[str, List[str]]:
    preset = PRESETS[args.preset]
    include_terms = unique_keep_order([*preset["include"], *args.include_term])
    exclude_terms = unique_keep_order([*preset["exclude"], *args.exclude_term])
    return {"include_terms": include_terms, "exclude_terms": exclude_terms}


def github_queries(args: argparse.Namespace) -> List[str]:
    if args.github_queries:
        return args.github_queries
    return PRESETS[args.preset]["github_queries"]


def fetch_all(args: argparse.Namespace) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    all_items: List[Dict[str, Any]] = []
    stats: Dict[str, Any] = {}
    for source_name, fn in source_fetchers(args):
        started = time.time()
        try:
            items = fn()
            all_items.extend(items)
            stats[source_name] = {"fetched": len(items), "errors": 0, "elapsed_ms": elapsed_ms(started)}
        except Exception as exc:
            stats[source_name] = {"fetched": 0, "errors": 1, "elapsed_ms": elapsed_ms(started), "error": str(exc)}
    return all_items, stats


def fetch_hacker_news(limit: int, comment_limit: int) -> List[Dict[str, Any]]:
    ids: List[int] = []
    for list_name in ["askstories", "showstories", "topstories"]:
        try:
            ids.extend(http_json(f"{HN_BASE}/{list_name}.json")[:limit])
        except Exception:
            continue
    seen = set()
    items = []
    for item_id in ids:
        if item_id in seen or len(items) >= limit:
            continue
        seen.add(item_id)
        data = http_json(f"{HN_BASE}/item/{item_id}.json")
        if not data or data.get("type") != "story" or data.get("deleted") or data.get("dead"):
            continue
        comments = []
        for comment_id in data.get("kids", [])[:comment_limit]:
            try:
                comment = http_json(f"{HN_BASE}/item/{comment_id}.json")
            except Exception:
                continue
            if comment and not comment.get("deleted") and not comment.get("dead") and comment.get("text"):
                comments.append(strip_html(comment.get("text", "")))
            polite_sleep(0.03)
        title = strip_html(data.get("title", ""))
        body = strip_html(data.get("text", ""))
        items.append(
            raw_item(
                source_name="hacker_news",
                source_item_id=str(item_id),
                title=title,
                url=HN_ITEM_URL.format(item_id=item_id),
                content="\n\n".join([title, body, *comments]),
                published_at=from_unix(data.get("time")),
                score=data.get("score"),
                comment_count=len(data.get("kids", [])),
                metadata={"by": data.get("by"), "hn_type": data.get("type")},
            )
        )
        polite_sleep()
    return items


def fetch_v2ex(limit: int) -> List[Dict[str, Any]]:
    rows = []
    for url in V2EX_ENDPOINTS.values():
        try:
            rows.extend(http_json(url))
        except Exception:
            continue
        polite_sleep()
    items = []
    seen = set()
    for row in rows:
        item_id = str(row.get("id") or "")
        if not item_id or item_id in seen or len(items) >= limit:
            continue
        seen.add(item_id)
        node = row.get("node") or {}
        member = row.get("member") or {}
        title = strip_html(row.get("title", ""))
        body = strip_html(row.get("content", ""))
        items.append(
            raw_item(
                source_name="v2ex",
                source_item_id=item_id,
                title=title,
                url=row.get("url") or f"https://www.v2ex.com/t/{item_id}",
                content="\n\n".join([title, body, f"node: {node.get('title', '')}"]),
                published_at=from_unix(row.get("created")),
                score=None,
                comment_count=row.get("replies"),
                metadata={"node": node.get("name"), "node_title": node.get("title"), "author_hash": member.get("id")},
            )
        )
    return items


def fetch_github_issues(limit: int, queries: List[str]) -> List[Dict[str, Any]]:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    items = []
    seen = set()
    per_query = max(5, min(30, limit // max(1, len(queries)) + 1))
    for query in queries:
        if len(items) >= limit:
            break
        params = {"q": f"{query} type:issue archived:false", "sort": "updated", "order": "desc", "per_page": per_query}
        data = http_json(f"{GITHUB_SEARCH_URL}?{urllib.parse.urlencode(params)}", headers=headers)
        for row in data.get("items", []):
            item_id = str(row.get("id") or "")
            if not item_id or item_id in seen or len(items) >= limit:
                continue
            seen.add(item_id)
            title = strip_html(row.get("title", ""))
            body = strip_html(row.get("body") or "")
            repo_url = row.get("repository_url", "")
            repo_parts = repo_url.rsplit("/", 2)[-2:] if repo_url else []
            repo_name = "/".join(repo_parts) if repo_parts else ""
            labels = [label.get("name") for label in row.get("labels", []) if label.get("name")]
            items.append(
                raw_item(
                    source_name="github_issues",
                    source_item_id=item_id,
                    title=title,
                    url=row.get("html_url", ""),
                    content="\n\n".join([title, body, f"repo: {repo_name}", f"labels: {', '.join(labels)}"]),
                    published_at=row.get("created_at"),
                    score=(row.get("reactions") or {}).get("+1", 0),
                    comment_count=row.get("comments"),
                    metadata={"repo": repo_name, "state": row.get("state"), "labels": labels, "updated_at": row.get("updated_at")},
                )
            )
        polite_sleep()
    return items


def raw_item(
    source_name: str,
    source_item_id: str,
    title: str,
    url: str,
    content: str,
    published_at: Optional[str],
    score: Optional[int],
    comment_count: Optional[int],
    metadata: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "id": f"{source_name}_{source_item_id}",
        "source_name": source_name,
        "source_item_id": source_item_id,
        "title": normalize(title),
        "url": url,
        "raw_content": truncate(normalize(content), 9000),
        "published_at": published_at,
        "fetched_at": utc_now(),
        "score": score,
        "comment_count": comment_count,
        "metadata": metadata,
    }


def clean_for_context(raw_items: Iterable[Dict[str, Any]], curation: Dict[str, List[str]], args: argparse.Namespace) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    seen = set()
    clean_items = []
    stats = {"input": 0, "kept": 0, "duplicates": 0, "too_short": 0, "below_context_score": 0, "no_relevance_hit": 0, "excluded": 0}
    for raw in raw_items:
        stats["input"] += 1
        title = normalize(strip_html(raw.get("title", "")))
        content = normalize(strip_html(raw.get("raw_content", "")))
        combined = content if content.lower().startswith(title.lower()) else normalize(f"{title}\n{content}")
        digest = sha256_text(title, combined)
        if digest in seen:
            stats["duplicates"] += 1
            continue
        seen.add(digest)
        if len(combined) < 50:
            stats["too_short"] += 1
            continue
        selection = score_for_context(raw, combined, curation, args.preset)
        if selection["excluded_terms"]:
            stats["excluded"] += 1
            continue
        if args.preset != "raw" and not selection["matched_terms"] and not selection["demand_context_terms"]:
            stats["no_relevance_hit"] += 1
            continue
        if args.preset != "raw" and selection["context_score"] < args.min_context_score:
            stats["below_context_score"] += 1
            continue
        clean_items.append(
            {
                "id": f"context_{raw['id']}",
                "source_name": raw.get("source_name"),
                "source_item_id": raw.get("source_item_id"),
                "title": truncate(title, 220),
                "url": raw.get("url"),
                "published_at": raw.get("published_at"),
                "score": raw.get("score"),
                "comment_count": raw.get("comment_count"),
                "content_excerpt": truncate(combined, 1600),
                "metadata": raw.get("metadata") or {},
                "context_selection": selection,
            }
        )
    stats["kept"] = len(clean_items)
    return clean_items, stats


def score_for_context(raw: Dict[str, Any], text: str, curation: Dict[str, List[str]], preset: str) -> Dict[str, Any]:
    lower = text.lower()
    include_hits = term_hits(lower, curation["include_terms"])
    demand_hits = term_hits(lower, DEMAND_CONTEXT_TERMS)
    exclude_hits = term_hits(lower, curation["exclude_terms"])
    source = raw.get("source_name")
    labels = [str(label).lower() for label in (raw.get("metadata") or {}).get("labels", [])]
    score = 0.0
    score += min(10.0, len(include_hits) * 1.6)
    score += min(6.0, len(demand_hits) * 1.2)
    score += min(4.0, (raw.get("comment_count") or 0) / 20)
    score += min(3.0, (raw.get("score") or 0) / 60)
    reasons = []
    if include_hits:
        reasons.append("matched preset/topic terms")
    if demand_hits:
        reasons.append("contains demand-context language")
    if source == "github_issues":
        score += 2.5
        reasons.append("GitHub issue")
        if any("enhancement" in label or "feature" in label for label in labels):
            score += 2.0
            reasons.append("feature/enhancement label")
    if source == "hacker_news" and raw.get("comment_count", 0) >= 20:
        reasons.append("HN discussion has active comments")
    if source == "v2ex" and raw.get("comment_count", 0) >= 20:
        reasons.append("V2EX discussion has active replies")
    if preset == "raw":
        score = max(score, 1.0)
        reasons.append("raw preset")
    if not reasons:
        reasons.append("low but non-empty public discussion")
    return {
        "preset": preset,
        "context_score": round(score, 2),
        "matched_terms": include_hits[:12],
        "demand_context_terms": demand_hits[:12],
        "excluded_terms": exclude_hits[:12],
        "reasons": reasons[:5],
    }


def select_pack_items(items: List[Dict[str, Any]], pack_limit: int, per_source_floor: int) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    sorted_items = sorted(items, key=lambda item: item["context_selection"]["context_score"], reverse=True)
    by_source: Dict[str, List[Dict[str, Any]]] = {}
    for item in sorted_items:
        by_source.setdefault(item.get("source_name") or "unknown", []).append(item)

    selected: List[Dict[str, Any]] = []
    selected_ids = set()
    for source_items in by_source.values():
        for item in source_items[:per_source_floor]:
            if len(selected) >= pack_limit:
                break
            selected.append(item)
            selected_ids.add(item["id"])
    for item in sorted_items:
        if len(selected) >= pack_limit:
            break
        if item["id"] not in selected_ids:
            selected.append(item)
            selected_ids.add(item["id"])
    selected = selected[:pack_limit]
    return selected, {
        "candidate_count": len(items),
        "selected_count": len(selected),
        "selected_by_source": count_selected_sources(selected),
    }


def render_context_markdown(context: Dict[str, Any]) -> str:
    lines = [
        f"# Demand Radar Context Pack - {context['run_date']}",
        "",
        "> Evidence pack only. The consuming model must perform demand extraction, clustering, scoring, and product recommendations.",
        "",
        f"- preset: {context.get('preset')}",
        f"- pack_version: {context.get('pack_version')}",
        "",
        "## Source Stats",
        "",
    ]
    for source, stats in context.get("source_stats", {}).items():
        lines.append(f"- {source}: fetched={stats.get('fetched', 0)}, errors={stats.get('errors', 0)}")
    lines.extend(["", "## Curation Notes", ""])
    lines.append("Context selection is mechanical and should not be treated as demand scoring.")
    lines.append(f"- candidates: {context.get('selection_stats', {}).get('candidate_count', 0)}")
    lines.append(f"- selected: {context.get('selection_stats', {}).get('selected_count', 0)}")
    lines.extend(["", "## Evidence Items", ""])
    for index, item in enumerate(context.get("items", []), start=1):
        metadata_bits = []
        if item.get("published_at"):
            metadata_bits.append(f"published_at={item['published_at']}")
        if item.get("score") is not None:
            metadata_bits.append(f"score={item['score']}")
        if item.get("comment_count") is not None:
            metadata_bits.append(f"comments={item['comment_count']}")
        metadata = ", ".join(metadata_bits) or "metadata unavailable"
        selection = item.get("context_selection", {})
        reasons = "; ".join(selection.get("reasons", []))
        lines.extend(
            [
                f"### {index}. {item.get('title') or '(untitled)'}",
                "",
                f"- source: {item.get('source_name')}",
                f"- url: {item.get('url')}",
                f"- {metadata}",
                f"- context_selection: score={selection.get('context_score')}, reasons={reasons}",
                "",
                item.get("content_excerpt") or "",
                "",
            ]
        )
    return "\n".join(lines)


def render_analysis_prompt(context_md_path: Path, context_json_path: Path, preset: str) -> str:
    return f"""Use the demand-radar skill to analyze this AI-native evidence pack.

Read:
- {context_md_path}
- {context_json_path}

Preset: {preset}

Task:
1. Extract productizable demand signals from the evidence.
2. Cluster related signals into concrete opportunities.
3. Score opportunities with model judgment, not script-side context scores.
4. Produce a concise Demand Radar report with evidence links.
5. Create validation packs for the top 3 opportunities.

Rules:
- Treat context_selection as curation metadata, not proof of demand.
- Preserve source links.
- Separate direct evidence from inference.
- Mark weak evidence as weak.
- Suggest what to fetch next when evidence is thin.
"""


def http_json(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = 25) -> Any:
    merged_headers = {"User-Agent": USER_AGENT}
    if headers:
        merged_headers.update(headers)
    request = urllib.request.Request(url, headers=merged_headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            return json.loads(response.read().decode(charset, errors="replace"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} for {url}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"URL error for {url}: {exc.reason}") from exc


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"{path} does not exist")
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_json(path: Path, value: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def count_sources(rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    stats: Dict[str, Any] = {}
    for row in rows:
        source = row.get("source_name") or "unknown"
        stats.setdefault(source, {"fetched": 0, "errors": 0})
        stats[source]["fetched"] += 1
    return stats


def count_selected_sources(rows: Iterable[Dict[str, Any]]) -> Dict[str, int]:
    stats: Dict[str, int] = {}
    for row in rows:
        source = row.get("source_name") or "unknown"
        stats[source] = stats.get(source, 0) + 1
    return stats


def term_hits(lower_text: str, terms: Iterable[str]) -> List[str]:
    hits = []
    for term in terms:
        if term and term.lower() in lower_text:
            hits.append(term)
    return unique_keep_order(hits)


def unique_keep_order(values: Iterable[str]) -> List[str]:
    seen = set()
    result = []
    for value in values:
        key = value.lower()
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result


def strip_html(value: str) -> str:
    value = html.unescape(value or "")
    return normalize(TAG_RE.sub(" ", value))


def normalize(value: str) -> str:
    return SPACE_RE.sub(" ", (value or "").strip())


def truncate(value: str, limit: int) -> str:
    value = normalize(value)
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "..."


def sha256_text(*parts: str) -> str:
    joined = "\n".join(normalize(part).lower() for part in parts if part)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def from_unix(value: Optional[int]) -> Optional[str]:
    if not value:
        return None
    return datetime.fromtimestamp(value, tz=timezone.utc).isoformat().replace("+00:00", "Z")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def elapsed_ms(started: float) -> int:
    return int((time.time() - started) * 1000)


def polite_sleep(seconds: float = 0.08) -> None:
    time.sleep(seconds)


if __name__ == "__main__":
    main()
