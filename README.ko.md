# Demand Radar

[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md)

공개 토론에서 수요 신호를 발굴하기 위한 AI-native skill입니다.

Demand Radar는 Hacker News, V2EX, GitHub Issues 같은 공개 소스에서 대화를 수집하고, 모델이 소비하기 쉬운 evidence pack으로 정리합니다. 스크립트는 수집, 정리, 중복 제거, 컨텍스트 선별만 담당합니다. 수요 판단, 클러스터링, 점수화, 제품 전략은 agent가 수행합니다.

## 출력

```text
demand-radar-runs/YYYY-MM-DD/
  raw.jsonl
  context_pack.json
  context_pack.md
  analysis_prompt.md
  run_summary.json
```

## Quick Start

소스 확인:

```bash
python3 scripts/demand_radar_context.py probe
```

집중된 context pack 생성:

```bash
python3 scripts/demand_radar_context.py build --preset ai-devtools --out ./demand-radar-runs
```

출력 검증:

```bash
python3 scripts/demand_radar_context.py validate --date "$(date +%F)" --out ./demand-radar-runs
```

그다음 agent가 아래 파일을 읽게 하세요:

```text
demand-radar-runs/YYYY-MM-DD/analysis_prompt.md
demand-radar-runs/YYYY-MM-DD/context_pack.md
demand-radar-runs/YYYY-MM-DD/context_pack.json
```

## Presets

- `ai-devtools`: AI agents, 개발자 도구, 문서, 워크플로, MCP, BYOK, 컨텍스트 관리.
- `startup`: 창업자 pain point, SMB 워크플로, 가격, 대안, 고객 획득, 운영.
- `consumer`: 소비자 앱, 가정 워크플로, 개인 생산성, 로컬 서비스.
- `raw`: 넓은 탐색을 위한 최소 필터링 preset.

## Examples

의도한 리포트 형태는 [examples/sample-report.md](examples/sample-report.md)를 참고하세요.

## Skill Files

```text
SKILL.md                 # agent-facing workflow
scripts/                 # deterministic collection and context-pack generation
references/              # analysis schema, scoring rules, source policy, report template
examples/                # sample outputs
```

## Boundaries

- 공개적이고 접근 장벽이 낮은 소스만 사용합니다.
- 소스 링크와 메타데이터를 보존합니다.
- 컨텍스트 선별은 evidence curation이며 최종 수요 점수가 아닙니다.
- 비공개 또는 로그인 후 콘텐츠는 수집하지 않습니다.
- 인용은 짧게 유지하고, 출처 추적은 링크에 의존합니다.

## License

MIT. [LICENSE](LICENSE)를 참고하세요.
