# Demand Radar

[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

公開ディスカッションから需要シグナルを掘り起こす AI-native skill です。

Demand Radar は Hacker News、V2EX、GitHub Issues などの公開ソースから会話を収集し、モデルが読みやすい evidence pack に変換します。スクリプトは収集、クリーンアップ、重複排除、コンテキスト選別だけを担当します。需要判断、クラスタリング、スコアリング、プロダクト戦略は agent が行います。

## 出力

```text
demand-radar-runs/YYYY-MM-DD/
  raw.jsonl
  context_pack.json
  context_pack.md
  analysis_prompt.md
  run_summary.json
```

## Quick Start

ソースを確認:

```bash
python3 scripts/demand_radar_context.py probe
```

フォーカスした context pack を生成:

```bash
python3 scripts/demand_radar_context.py build --preset ai-devtools --out ./demand-radar-runs
```

出力を検証:

```bash
python3 scripts/demand_radar_context.py validate --date "$(date +%F)" --out ./demand-radar-runs
```

その後、agent に以下を読ませます:

```text
demand-radar-runs/YYYY-MM-DD/analysis_prompt.md
demand-radar-runs/YYYY-MM-DD/context_pack.md
demand-radar-runs/YYYY-MM-DD/context_pack.json
```

## Presets

- `ai-devtools`: AI agents、開発者ツール、ドキュメント、ワークフロー、MCP、BYOK、コンテキスト管理。
- `startup`: 創業者の課題、SMB ワークフロー、価格、代替案、獲得、オペレーション。
- `consumer`: コンシューマーアプリ、家庭内ワークフロー、個人生産性、ローカルサービス。
- `raw`: 最小限のフィルタリングで広く探索するための preset。

## Examples

レポート形式は [examples/sample-report.md](examples/sample-report.md) を参照してください。

## Skill Files

```text
SKILL.md                 # agent 向けワークフロー
scripts/                 # 決定的な収集と context pack 生成
references/              # 分析 schema、スコアリングルール、ソースポリシー、レポートテンプレート
examples/                # サンプル出力
```

## Boundaries

- 公開され、アクセスしやすいソースを使う。
- ソースリンクとメタデータを保持する。
- コンテキスト選別は evidence curation であり、最終的な需要スコアではない。
- 非公開またはログイン後のコンテンツは収集しない。
- 引用は短くし、出典追跡はリンクに依存する。

## License

MIT。詳しくは [LICENSE](LICENSE) を参照してください。
