# Trazabilidad: criterio de aceptación → test

Tarea T10 (rol QA, nivel medium). Cada criterio de `docs/02-historias-de-usuario.md`
tiene al menos un test. La palabra clave del nombre del test es la que usan los
validadores (`pytest -k <palabra>`).

| Historia | Criterio | Tests | Palabra clave |
|---|---|---|---|
| HU-01 | 21 columnas del contrato, sin duplicados | `test_ingest_columns_match_contract`, `test_schema_*` | ingest, schema |
| HU-01 | Sin nulos tras limpiar y conteo de correcciones | `test_schema_cleaning_leaves_no_nulls_and_logs_coercions` | schema |
| HU-02 | Supera al modelo trivial | `test_pipeline_beats_dummy_on_synthetic` + umbral en `metrics.json` | pipeline |
| HU-02 | Sin identificadores ni atributos sensibles | `test_pipeline_excludes_id_target_and_sensitive` | pipeline |
| HU-03 | Regla de decisión por coste | `test_pipeline_decision_rule_is_cost_based`, `test_pipeline_policy_*` | pipeline |
| HU-04 | Respuesta válida de `/predict` | `test_contract_predict_returns_valid_prediction`, `test_contract_health` | contract |
| HU-04 | 422 fuera de contrato | `test_contract_rejects_out_of_range`, `test_adversarial_*` | contract, adversarial |
| HU-04 | Probabilidad acotada en extremos | `test_guardrail_probability_bounds_on_extremes` | guardrail |
| HU-04 | Herramienta MCP | `test_mcp_*` | mcp |
| HU-04 | p95 < 200 ms | `kkbox.perf` → `reports/perf.json` (umbral en el validador) | — |
| HU-05 | Modelo sin atributos sensibles | `kkbox.compliance` → `reports/compliance.json` | — |

Los tests usan datos **sintéticos** con el mismo esquema que el dataset real
(`conftest.py`): la CI no descarga datos ni depende de ellos. Las métricas sobre
los datos reales se comprueban con `metric_threshold` sobre `reports/*.json`.
