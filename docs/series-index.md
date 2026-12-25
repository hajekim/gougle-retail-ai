# Complete 19-Post Engineering Series Index

All 19 Korean technical blog posts across the three Gougle Retail AI series, mapped to their plane, live URL, and companion repository.

## Plane 1: GougleStore B2E (7 Parts)
Repository: [`hajekim/gougle-store`](https://github.com/hajekim/gougle-store) (pinned `28504c9`)

| Part | Date | Title | Key Modules |
| :-: | :---: | :--- | :--- |
| 1/7 | 2026-12-22 | [[구오글스토어 B2E 1/7] 정형 데이터와 Agents Schema 설계](https://haje.dev/guoglestore/01-bigquery/) | `phase1_data/`, `dbt_project/` |
| 2/7 | 2026-12-22 | [[구오글스토어 B2E 2/7] 비정형 지식과 OKF v0.3 거버넌스](https://haje.dev/guoglestore/02-okf/) | `okf_bundle/`, `validate_okf.py` |
| 3/7 | 2026-12-22 | [[구오글스토어 B2E 3/7] LangGraph 기반 분석 에이전트 구현](https://haje.dev/guoglestore/03-agent/) | `phase2_agent/` |
| 4/7 | 2026-12-22 | [[구오글스토어 B2E 4/7] Holdout 격리 평가와 프롬프트 힐클라이밍](https://haje.dev/guoglestore/04-eval/) | `eval/run_eval.py`, `eval/run_rag_vs_okf.py` |
| 5/7 | 2026-12-22 | [[구오글스토어 B2E 5/7] Cloud Run 배포와 Gemini Enterprise A2A 연동](https://haje.dev/guoglestore/05-a2a/) | `phase3_enterprise/a2a_server.py` |
| 6/7 | 2026-12-22 | [[구오글스토어 B2E 6/7] Spanner Graph 추적과 CQRS HITL 실행](https://haje.dev/guoglestore/06-graph/) | `phase3_enterprise/action_subgraph.py`, `spanner_live.py` |
| 7/7 | 2026-12-22 | [[구오글스토어 B2E 7/7] 엔터프라이즈 AI 에이전트 참조 아키텍처](https://haje.dev/guoglestore/07-arch/) | `docs/assets/07a-*.svg`, `07b-*.svg` |

---

## Plane 2: GougleShop B2C (6 Parts)
Repository: [`hajekim/gougle-shop`](https://github.com/hajekim/gougle-shop) (pinned `7ad2c40`)

| Part | Date | Title | Key Modules |
| :-: | :---: | :--- | :--- |
| 1/6 | 2026-12-23 | [[구오글샵 B2C 1/6] B2E에서 B2C로, 신뢰 경계 분리](https://haje.dev/guogleshop/01-projection/) | `shop_data/projection.py`, `okf_customer_bundle/` |
| 2/6 | 2026-12-23 | [[구오글샵 B2C 2/6] 한국어 하이브리드 RRF 검색과 비교 UX](https://haje.dev/guogleshop/02-search/) | `shop_core/search.py`, `shop_core/repository.py` |
| 3/6 | 2026-12-23 | [[구오글샵 B2C 3/6] Zero-Trust 정산과 PG 비동기 상태 머신](https://haje.dev/guogleshop/03-transactions/) | `shop_core/pricing.py`, `shop_api/app.py` |
| 4/6 | 2026-12-23 | [[구오글샵 B2C 4/6] 실시간 SSE 스트리밍과 멀티턴 체크포인터](https://haje.dev/guogleshop/04-streaming/) | `shop_agent/graph_agent.py`, `frontend/` |
| 5/6 | 2026-12-23 | [[구오글샵 B2C 5/6] 4중 보안 검증, 힐클라이밍과 유닛 이코노믹스](https://haje.dev/guogleshop/05-redteam-perf/) | `eval/run_security_ablation.py`, `eval/run_prompt_router_hillclimb.py` |
| 6/6 | 2026-12-23 | [[구오글샵 B2C 6/6] 서버리스 배포와 B2E+B2C 통합 참조 아키텍처](https://haje.dev/guogleshop/06-architecture/) | `Dockerfile`, `eval/run_b2c_live_eval.py` |

---

## Plane 3: GougleStyle RecSys (6 Parts)
Repository: [`hajekim/gougle-style`](https://github.com/hajekim/gougle-style) (pinned `35f76cb`)

| Part | Date | Title | Key Modules |
| :-: | :---: | :--- | :--- |
| 1/6 | 2026-12-29 | [[구오글스타일 RecSys 1/6] 패션 추천 데이터셋과 멀티모달 임베딩](https://haje.dev/gouglestyle/01-data-multimodal/) | `style_data/dataset_builder.py`, `multimodal.py` |
| 2/6 | 2026-12-30 | [[구오글스타일 RecSys 2/6] 4-Channel 후보 추출과 Cold-Start 복원](https://haje.dev/gouglestyle/02-retrieval/) | `style_models/retrieval.py`, `eval/run_exp1_retrieval.py` |
| 3/6 | 2026-12-31 | [[구오글스타일 RecSys 3/6] 컨텍스트 랭킹(LightGBM)과 확률 보정](https://haje.dev/gouglestyle/03-ranking/) | `style_models/features.py`, `ranker.py` |
| 4/6 | 2027-01-01 | [[구오글스타일 RecSys 4/6] 추천에서 LLM의 역할과 지연, 비용 한계](https://haje.dev/gouglestyle/04-llm-role/) | `style_llm/fashion_llm.py`, `eval/run_exp3_llm_role.py` |
| 5/6 | 2027-01-02 | [[구오글스타일 RecSys 5/6] Decision Model 최적화, OPE와 A/B 가드레일](https://haje.dev/gouglestyle/05-decision-model/) | `style_decision/bandit.py`, `slate_optimizer.py` |
| 6/6 | 2027-01-03 | [[구오글스타일 RecSys 6/6] 실시간 서빙 계약, 참조 아키텍처와 TCO](https://haje.dev/gouglestyle/06-architecture/) | `style_api/app.py`, `eval/run_exp5_cloud_tco.py` |
