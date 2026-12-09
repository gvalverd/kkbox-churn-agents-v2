"""HU-01: datos fiables. Filtros: -k ingest, -k schema."""

from kkbox.data import EXPECTED_COLUMNS, check_schema, clean


def test_ingest_columns_match_contract(raw_df):
    assert list(raw_df.columns) == EXPECTED_COLUMNS


def test_schema_ok_on_valid_data(raw_df):
    assert check_schema(raw_df) == []


def test_schema_detects_missing_column(raw_df):
    errors = check_schema(raw_df.drop(columns=["tenure"]))
    assert any("tenure" in e for e in errors)


def test_schema_detects_bad_target(raw_df):
    bad = raw_df.copy()
    bad.loc[0, "Churn"] = "Maybe"
    assert any("objetivo" in e for e in check_schema(bad))


def test_schema_cleaning_leaves_no_nulls_and_logs_coercions(raw_df):
    df, log = clean(raw_df)
    assert df.isna().sum().sum() == 0
    assert log["TotalCharges_coerced_nulls"] == int((raw_df["tenure"] == 0).sum())
    # los blancos son clientes sin facturar todavía: su total real es 0
    assert (df.loc[raw_df["tenure"] == 0, "TotalCharges"] == 0).all()
