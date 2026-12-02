from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPORT_DIR = ROOT / "data" / "exports"

# Charger les trois sources
dcc = pd.read_csv(EXPORT_DIR / "dcc_correlations.csv")
rolling = pd.read_csv(EXPORT_DIR / "covar_rolling_all_banks.csv")
anomalies = pd.read_csv(EXPORT_DIR / "ia_anomalies.csv")

# Normaliser les dates
for df in (dcc, rolling, anomalies):
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")

# Vérifier les colonnes requises
required_dcc = {"date", "correlation_moyenne"}
required_rolling = {"date", "covar_distress"}
required_ia = {"date", "anomaly_score"}

assert required_dcc.issubset(dcc.columns), dcc.columns.tolist()
assert required_rolling.issubset(rolling.columns), rolling.columns.tolist()
assert required_ia.issubset(anomalies.columns), anomalies.columns.tolist()

# Moyenne des CoVaR distress des cinq banques pour chaque date
covar_system = (
    rolling.groupby("date", as_index=False)["covar_distress"]
    .mean()
    .rename(columns={"covar_distress": "covar_systeme"})
)

# Garder uniquement les dates communes aux trois sources
indicators = (
    dcc[["date", "correlation_moyenne"]]
    .merge(covar_system, on="date", how="inner")
    .merge(
        anomalies[["date", "anomaly_score"]],
        on="date",
        how="inner"
    )
)

indicators = indicators.sort_values("date")

# Colonnes attendues par le wizard Odoo
indicators = indicators.rename(columns={"anomaly_score": "score_anomalie"})
indicators = indicators[["date", "correlation_moyenne", "covar_systeme", "score_anomalie"]]

# Vérifications
assert not indicators.empty
assert indicators["date"].is_unique
assert indicators.notna().all().all()

output = EXPORT_DIR / "ews_indicateurs.csv"
indicators.to_csv(output, index=False)

print("========== EXPORT EWS ==========")
print("Nombre de dates :", len(indicators))
print("Période :", indicators["date"].min(), "->", indicators["date"].max())
print("Valeurs manquantes :", indicators.isna().sum().sum())
print("Fichier créé :", output)
print(indicators.head())
print(indicators.tail())