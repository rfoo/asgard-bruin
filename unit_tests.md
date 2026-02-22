# Unit-Tests je Phase (A-H + DuckLake Phase 2)

## Kurzfassung
Diese Spezifikation definiert verpflichtende Unit-Tests für jede Phase des Umsetzungsplans.
Eine Phase ist erst abgeschlossen, wenn alle zugeordneten Unit-Tests grün sind.

## Öffentliche Interfaces/Erweiterungen
1. Pytest-Marker pro Phase:
- `phase_a`, `phase_b`, `phase_c`, `phase_d`, `phase_e`, `phase_f`, `phase_g`, `phase_h`
- `phase_p2_1`, `phase_p2_2`, `phase_p2_3`, `phase_p2_4`, `phase_p2_5`, `phase_p2_6`, `phase_p2_7`

2. Standard-Gate pro Phase:
- `pytest -m <phase_marker> -q`
- `pytest tests/unit -q`

3. Teststruktur:
- `tests/unit/phase_a/`
- `tests/unit/phase_b/`
- `tests/unit/phase_c/`
- `tests/unit/phase_d/`
- `tests/unit/phase_e/`
- `tests/unit/phase_f/`
- `tests/unit/phase_g/`
- `tests/unit/phase_h/`
- `tests/unit/ducklake/`

## Unit-Tests pro Phase

### Phase A (Bootstrap)
Datei: `tests/unit/phase_a/test_bootstrap.py`
1. `test_env_defaults_are_applied_when_missing`
- Prüft, dass Default-Pfade für `data/raw` und `data/curated.duckdb` korrekt gesetzt werden.
2. `test_doctor_detects_missing_required_tools`
- Prüft, dass `doctor` bei fehlendem Tool mit verständlicher Fehlermeldung fehlschlägt.

Datei: `tests/unit/phase_a/test_init_duckdb.py`
1. `test_init_sql_contains_required_schemas`
- Prüft, dass `stg` und `mart` in Initialisierung vorhanden sind.
2. `test_init_is_idempotent`
- Simuliert mehrfaches Ausführen ohne Seiteneffekte im Plan.

### Phase B (Extract/Load)
Datei: `tests/unit/phase_b/test_raw_paths.py`
1. `test_partition_path_builder_uses_dt_format`
- Prüft Format `dt=YYYY-MM-DD`.
2. `test_invalid_run_date_is_rejected`
- Prüft Validierung für ungültige Datumswerte.

Datei: `tests/unit/phase_b/test_extract_contract.py`
1. `test_extract_returns_record_count_and_output_path`
- Prüft standardisierte Rückgabe/Metadaten.
2. `test_append_only_mode_never_overwrites_existing_partition`
- Prüft Überschreibschutz.

### Phase C (Staging)
Datei: `tests/unit/phase_c/test_stg_normalization.py`
1. `test_order_status_mapping_normalizes_to_allowed_domain`
- Prüft Status-Mapping auf erlaubte Werte.
2. `test_email_normalization_is_lowercase_and_trimmed`
- Prüft Normalisierung fachkritischer Felder.

Datei: `tests/unit/phase_c/test_stg_dedup.py`
1. `test_dedup_keeps_latest_record_by_updated_at_utc`
- Prüft deterministische Dedup-Regel.
2. `test_dedup_is_stable_for_identical_timestamps`
- Prüft Tie-Breaker-Logik.

### Phase D (Mart)
Datei: `tests/unit/phase_d/test_keys_and_dates.py`
1. `test_surrogate_key_is_deterministic`
- Prüft, dass gleiche Natural Keys gleiche `*_key` liefern.
2. `test_date_id_conversion_matches_yyyymmdd_int`
- Prüft Datumskey-Konvention.

Datei: `tests/unit/phase_d/test_fact_build_logic.py`
1. `test_fct_orders_grain_builder_returns_one_row_per_order`
- Prüft Grain-Logik der Fakt-Tabelle.
2. `test_agg_revenue_daily_formula_is_consistent`
- Prüft Berechnungsfunktionen für Aggregatfelder.

### Phase E (Checks)
Datei: `tests/unit/phase_e/test_check_runner.py`
1. `test_check_runner_fails_fast_on_error`
- Prüft Fail-Fast-Verhalten.
2. `test_check_runner_exit_code_zero_on_all_pass`
- Prüft Exit-Code-Vertrag.

Datei: `tests/unit/phase_e/test_check_specs.py`
1. `test_unique_check_spec_contains_required_fields`
- Prüft Spezifikation für Unique-Checks.
2. `test_not_null_check_spec_contains_required_fields`
- Prüft Spezifikation für Not-Null-Checks.

### Phase F (UI/Workflow)
Datei: `tests/unit/phase_f/test_metabase_config.py`
1. `test_metabase_duckdb_path_resolution_uses_env`
- Prüft Pfadauflösung aus `.env`.
2. `test_metabase_visibility_rules_hide_stg_by_default`
- Prüft Konfigregel für Sichtbarkeit.

Datei: `tests/unit/phase_f/test_duckdb_ui_commands.py`
1. `test_duckdb_ui_command_builder_uses_curated_db_path`
- Prüft Startkommando-Aufbau.
2. `test_duckdb_ui_command_rejects_empty_db_path`
- Prüft Validierung.

### Phase G (Wartbarkeit/Rebuild)
Datei: `tests/unit/phase_g/test_backfill_planner.py`
1. `test_backfill_generates_inclusive_date_range`
- Prüft `--from`/`--to` Planung.
2. `test_backfill_rejects_from_after_to`
- Prüft Fehlerszenario.

Datei: `tests/unit/phase_g/test_config_loader.py`
1. `test_config_loader_merges_defaults_and_env`
- Prüft Merge-Verhalten.
2. `test_config_loader_never_logs_secret_values`
- Prüft Secret-Schutz im Logging.

### Phase H (Governance)
Datei: `tests/unit/phase_h/test_data_dictionary_template.py`
1. `test_dictionary_template_contains_required_sections`
- Prüft Pflichtsektionen (Grain, Owner, Refresh, Spalten).
2. `test_dictionary_entry_validator_rejects_missing_grain`
- Prüft Validator.

Datei: `tests/unit/phase_h/test_contract_checks.py`
1. `test_schema_contract_diff_detects_removed_column`
- Prüft Breaking-Change-Erkennung.
2. `test_schema_contract_diff_ignores_column_order_only_changes`
- Prüft tolerierte Änderungen.

### Phase P2.1 (DuckLake Spike)
Datei: `tests/unit/ducklake/test_init_paths.py`
1. `test_ducklake_catalog_path_defaults_under_data`
2. `test_ducklake_data_path_defaults_under_data`

Datei: `tests/unit/ducklake/test_extension_version_pin.py`
1. `test_extension_version_must_be_explicit_not_latest`
2. `test_init_fails_when_version_missing`

### Phase P2.2 (Storage-Mode Interface)
Datei: `tests/unit/ducklake/test_storage_mode_parser.py`
1. `test_storage_mode_accepts_duckdb_file_and_ducklake`
2. `test_storage_mode_rejects_unknown_value`

Datei: `tests/unit/ducklake/test_connection_factory.py`
1. `test_connection_factory_returns_ducklake_connection_for_mode`
2. `test_connection_factory_returns_duckdb_file_connection_for_mode`

### Phase P2.3 (Rebuild-Migration)
Datei: `tests/unit/ducklake/test_rebuild_plan.py`
1. `test_rebuild_plan_reads_only_from_raw_inputs`
2. `test_rebuild_plan_preserves_entity_execution_order`

Datei: `tests/unit/ducklake/test_copy_migration_guard.py`
1. `test_copy_migration_is_explicitly_blocked`
2. `test_guard_error_message_contains_remediation`

### Phase P2.4 (Quality-Härtung)
Datei: `tests/unit/ducklake/test_check_spec_generation.py`
1. `test_ducklake_check_specs_include_fk_and_domain_checks`
2. `test_ducklake_check_specs_include_uniqueness_and_not_null`

Datei: `tests/unit/ducklake/test_schema_contract_diff.py`
1. `test_contract_detects_type_change_as_breaking`
2. `test_contract_detects_missing_required_column`

### Phase P2.5 (Wartung)
Datei: `tests/unit/ducklake/test_maintenance_command_builder.py`
1. `test_maintenance_builds_snapshot_expiry_command`
2. `test_maintenance_builds_compaction_command`

Datei: `tests/unit/ducklake/test_maintenance_schedule_policy.py`
1. `test_daily_and_weekly_jobs_are_configured`
2. `test_invalid_schedule_configuration_is_rejected`

### Phase P2.6 (Serving Publish)
Datei: `tests/unit/ducklake/test_publish_scope_mart_only.py`
1. `test_publish_includes_only_mart_schema_objects`
2. `test_publish_excludes_stg_schema_objects`

Datei: `tests/unit/ducklake/test_publish_atomic_swap.py`
1. `test_publish_uses_temp_target_then_swap`
2. `test_publish_rolls_back_on_failure`

### Phase P2.7 (Cutover/Rollback)
Datei: `tests/unit/ducklake/test_cutover_env_switch.py`
1. `test_cutover_sets_storage_mode_to_ducklake`
2. `test_cutover_requires_preflight_pass`

Datei: `tests/unit/ducklake/test_rollback_preconditions.py`
1. `test_rollback_sets_storage_mode_to_duckdb_file`
2. `test_rollback_is_allowed_without_data_migration`

## Ausführung je Phase
1. `pytest -m <phase_marker> -q`
2. `pytest tests/unit -q`
3. Optional CI-Gate: beide Kommandos müssen grün sein.

## Annahmen und Defaults
1. Test-Runner ist `pytest`.
2. Unit-Tests sind ohne echte Produktivdaten lauffähig.
3. I/O-nahe Komponenten werden in Unit-Tests gemockt.
4. SQL/Data-Checks und Smoke-Tests bleiben zusätzlich verpflichtend.
5. Ohne grüne Unit-Tests gilt keine Phase als abgeschlossen.
