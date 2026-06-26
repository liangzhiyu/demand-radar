# Demand Radar

[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

面向公开讨论的 AI-native 需求挖掘 skill。

Demand Radar 会从 Hacker News、V2EX、GitHub Issues 等公开来源采集讨论，并整理成模型可消费的证据包。脚本只负责采集、清洗、去重和上下文筛选；需求判断、聚类、评分和产品策略交给你的 agent 完成。

## 产物

```text
demand-radar-runs/YYYY-MM-DD/
  raw.jsonl
  context_pack.json
  context_pack.md
  analysis_prompt.md
  run_summary.json
```

## 快速开始

探测数据源：

```bash
python3 scripts/demand_radar_context.py probe
```

生成聚焦的 context pack：

```bash
python3 scripts/demand_radar_context.py build --preset ai-devtools --out ./demand-radar-runs
```

验证输出：

```bash
python3 scripts/demand_radar_context.py validate --date "$(date +%F)" --out ./demand-radar-runs
```

然后让你的 agent 读取：

```text
demand-radar-runs/YYYY-MM-DD/analysis_prompt.md
demand-radar-runs/YYYY-MM-DD/context_pack.md
demand-radar-runs/YYYY-MM-DD/context_pack.json
```

## Presets

- `ai-devtools`：AI agents、开发者工具、文档、工作流、MCP、BYOK、上下文管理。
- `startup`：创始人痛点、SMB 工作流、定价、替代方案、获客、运营。
- `consumer`：消费级 app、家庭工作流、个人效率、本地服务。
- `raw`：最少过滤，适合广泛探索。

## 示例

查看 [examples/sample-report.md](examples/sample-report.md) 了解报告形态。

## Skill 文件

```text
SKILL.md                 # 面向 agent 的工作流说明
scripts/                 # 确定性的采集和 context pack 生成脚本
references/              # 分析 schema、评分规则、来源策略、报告模板
examples/                # 示例输出
```

## 边界

- 只使用公开、低摩擦的数据源。
- 保留来源链接和元数据。
- 把上下文筛选视为证据整理，不把它当作最终需求评分。
- 不抓取私有或登录后内容。
- 摘录保持简短，依赖链接追溯来源。

## License

MIT。见 [LICENSE](LICENSE)。
