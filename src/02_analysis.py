"""
02_analysis.py
==============
Pipeline completo de analise e Machine Learning sobre o catalogo Kepler KOI.

Pergunta de investigacao
-------------------------
A partir APENAS de caracteristicas observacionais (transito + estrela
hospedeira), e possivel classificar automaticamente um Kepler Object of
Interest (KOI) como CONFIRMED, CANDIDATE ou FALSE POSITIVE? Quais variaveis
mais ajudam a separar essas classes?

Cuidado metodologico central: as colunas koi_fpflag_* e koi_score sao
"respostas" derivadas do proprio pipeline de vetting da NASA. Inclui-las
seria vazamento de rotulo (data leakage). Por isso sao EXCLUIDAS das
features e usadas somente como comparacao/discussao.

Saidas:
 - figures/*.png        (graficos de EDA e avaliacao)
 - outputs/metrics.json (metricas dos modelos)
 - outputs/classification_report.txt
 - outputs/model_comparison.csv

Uso:
    python src/02_analysis.py
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # backend sem janela (gera arquivos)
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, label_binarize
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score, f1_score, classification_report, confusion_matrix,
    roc_auc_score, roc_curve, balanced_accuracy_score,
)

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", palette="deep")
RNG = 42

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
FIG.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

# Ordem fixa das classes para graficos/relatorios consistentes
CLASSES = ["FALSE POSITIVE", "CANDIDATE", "CONFIRMED"]

# Features observacionais (SEM vazamento de rotulo)
FEATURES = [
    "koi_period", "koi_duration", "koi_depth", "koi_prad", "koi_teq",
    "koi_insol", "koi_model_snr", "koi_impact", "koi_num_transits",
    "koi_count", "koi_tce_plnt_num",
    "koi_steff", "koi_slogg", "koi_srad", "koi_kepmag",
]
# Rotulos amigaveis para os graficos
PRETTY = {
    "koi_period": "Periodo orbital (dias)",
    "koi_duration": "Duracao do transito (h)",
    "koi_depth": "Profundidade do transito (ppm)",
    "koi_prad": "Raio planetario (R_terra)",
    "koi_teq": "Temp. de equilibrio (K)",
    "koi_insol": "Fluxo de insolacao (S_terra)",
    "koi_model_snr": "SNR do transito",
    "koi_impact": "Parametro de impacto",
    "koi_num_transits": "N. de transitos observados",
    "koi_count": "N. de planetas no sistema",
    "koi_tce_plnt_num": "Numero do TCE",
    "koi_steff": "Temp. efetiva da estrela (K)",
    "koi_slogg": "log g da estrela",
    "koi_srad": "Raio estelar (R_sol)",
    "koi_kepmag": "Magnitude Kepler",
}


def savefig(name: str) -> None:
    plt.tight_layout()
    plt.savefig(FIG / name, dpi=130, bbox_inches="tight")
    plt.close()
    print("  figura ->", name)


# ---------------------------------------------------------------------------
# 1. CARGA
# ---------------------------------------------------------------------------
def load_data() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "data" / "koi_cumulative.csv")
    print(f"Dataset bruto: {df.shape[0]} linhas x {df.shape[1]} colunas")
    return df


# ---------------------------------------------------------------------------
# 2. ANALISE EXPLORATORIA (EDA)
# ---------------------------------------------------------------------------
def eda(df: pd.DataFrame) -> None:
    print("\n[EDA] gerando graficos exploratorios...")

    # 2.1 Distribuicao das classes
    plt.figure(figsize=(7, 4.5))
    order = df["koi_disposition"].value_counts().index
    ax = sns.countplot(data=df, x="koi_disposition", order=order)
    for p in ax.patches:
        ax.annotate(int(p.get_height()), (p.get_x() + p.get_width() / 2, p.get_height()),
                    ha="center", va="bottom", fontsize=10)
    plt.title("Distribuicao das classes (koi_disposition)")
    plt.xlabel("Disposicao"); plt.ylabel("N. de objetos")
    savefig("01_distribuicao_classes.png")

    # 2.2 Mapa de dados faltantes
    miss = (df[FEATURES].isna().mean() * 100).sort_values(ascending=True)
    plt.figure(figsize=(7, 6))
    sns.barplot(x=miss.values, y=[PRETTY.get(c, c) for c in miss.index], color="#c44e52")
    plt.title("Percentual de valores ausentes por variavel")
    plt.xlabel("% ausente"); plt.ylabel("")
    savefig("02_dados_faltantes.png")

    # 2.3 Heatmap de correlacao
    plt.figure(figsize=(9, 7.5))
    corr = df[FEATURES].corr()
    sns.heatmap(corr, cmap="coolwarm", center=0, square=True,
                cbar_kws={"shrink": .7}, linewidths=.4)
    plt.title("Correlacao de Pearson entre features observacionais")
    savefig("03_correlacao.png")

    # 2.4 Distribuicoes por classe (variaveis-chave, escala log quando faz sentido)
    key = ["koi_prad", "koi_period", "koi_model_snr", "koi_depth",
           "koi_duration", "koi_teq"]
    logvars = {"koi_prad", "koi_period", "koi_model_snr", "koi_depth"}
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    for ax, col in zip(axes.ravel(), key):
        data = df[[col, "koi_disposition"]].copy()
        if col in logvars:
            data = data[data[col] > 0]
            data[col] = np.log10(data[col])
            xlab = f"log10({PRETTY[col]})"
        else:
            xlab = PRETTY[col]
        for cls in CLASSES:
            sub = data[data["koi_disposition"] == cls][col].dropna()
            sns.kdeplot(sub, ax=ax, label=cls, fill=True, alpha=.25, linewidth=1.5)
        ax.set_title(PRETTY[col]); ax.set_xlabel(xlab)
        ax.legend(fontsize=8)
    fig.suptitle("Distribuicao de variaveis-chave por classe", fontsize=14, y=1.01)
    savefig("04_distribuicoes_por_classe.png")

    # 2.5 Dispersao raio x periodo (espaco classico de exoplanetas)
    plt.figure(figsize=(8.5, 6))
    sub = df[(df.koi_prad > 0) & (df.koi_period > 0)]
    sns.scatterplot(data=sub, x="koi_period", y="koi_prad",
                    hue="koi_disposition", hue_order=CLASSES,
                    s=12, alpha=.5, edgecolor=None)
    plt.xscale("log"); plt.yscale("log")
    plt.axhline(15, ls="--", c="gray", lw=1)  # ~ limite de planetas gigantes
    plt.title("Raio planetario vs periodo orbital")
    plt.xlabel("Periodo orbital (dias, log)")
    plt.ylabel("Raio planetario (R_terra, log)")
    plt.legend(title="Disposicao")
    savefig("05_raio_vs_periodo.png")
    print("[EDA] concluida.")


# ---------------------------------------------------------------------------
# 3. PRE-PROCESSAMENTO + MODELOS
# ---------------------------------------------------------------------------
def build_models() -> dict:
    """Cria pipelines. Modelos lineares precisam de imputacao+escala;
    arvores lidam com escalas distintas e (HGB) com NaN nativamente."""
    num_linear = Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("sc", StandardScaler()),
    ])
    pre_linear = ColumnTransformer([("num", num_linear, FEATURES)])

    pre_tree = ColumnTransformer(
        [("num", SimpleImputer(strategy="median"), FEATURES)])

    return {
        "Regressao Logistica": Pipeline([
            ("pre", pre_linear),
            ("clf", LogisticRegression(max_iter=2000, class_weight="balanced",
                                       multi_class="multinomial", C=1.0)),
        ]),
        "Random Forest": Pipeline([
            ("pre", pre_tree),
            ("clf", RandomForestClassifier(
                n_estimators=400, max_depth=None, min_samples_leaf=2,
                class_weight="balanced_subsample", n_jobs=-1, random_state=RNG)),
        ]),
        "Gradient Boosting (HGB)": Pipeline([
            # HGB aceita NaN; ainda assim imputamos para uniformidade
            ("pre", pre_tree),
            ("clf", HistGradientBoostingClassifier(
                max_iter=400, learning_rate=0.07, max_depth=None,
                l2_regularization=1.0, random_state=RNG)),
        ]),
    }


def evaluate(df: pd.DataFrame) -> dict:
    print("\n[MODELAGEM] preparando dados...")
    data = df.dropna(subset=["koi_disposition"]).copy()
    X = data[FEATURES]
    y = data["koi_disposition"]

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=RNG)
    print(f"  treino={len(X_tr)}  teste={len(X_te)}")

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RNG)
    models = build_models()
    results = {}
    rows = []
    fitted = {}

    for name, pipe in models.items():
        print(f"\n  >>> {name}")
        cv_f1 = cross_val_score(pipe, X_tr, y_tr, cv=cv,
                                scoring="f1_macro", n_jobs=-1)
        pipe.fit(X_tr, y_tr)
        fitted[name] = pipe
        pred = pipe.predict(X_te)

        acc = accuracy_score(y_te, pred)
        bacc = balanced_accuracy_score(y_te, pred)
        f1m = f1_score(y_te, pred, average="macro")

        # ROC AUC one-vs-rest (macro), se o modelo tiver predict_proba
        try:
            proba = pipe.predict_proba(X_te)
            yb = label_binarize(y_te, classes=pipe.classes_)
            auc = roc_auc_score(yb, proba, average="macro", multi_class="ovr")
        except Exception:
            auc = float("nan")

        print(f"      CV f1_macro = {cv_f1.mean():.3f} +/- {cv_f1.std():.3f}")
        print(f"      teste: acc={acc:.3f}  bal_acc={bacc:.3f} "
              f"f1_macro={f1m:.3f}  auc_ovr={auc:.3f}")

        results[name] = {
            "cv_f1_macro_mean": float(cv_f1.mean()),
            "cv_f1_macro_std": float(cv_f1.std()),
            "test_accuracy": float(acc),
            "test_balanced_accuracy": float(bacc),
            "test_f1_macro": float(f1m),
            "test_auc_ovr_macro": float(auc),
        }
        rows.append({"Modelo": name, "CV f1_macro": round(cv_f1.mean(), 3),
                     "Acuracia": round(acc, 3), "Bal. acc": round(bacc, 3),
                     "F1 macro": round(f1m, 3), "AUC (OvR)": round(auc, 3)})

    comp = pd.DataFrame(rows)
    comp.to_csv(OUT / "model_comparison.csv", index=False)
    print("\n[MODELAGEM] comparacao:\n", comp.to_string(index=False))

    # Melhor modelo pela F1 macro de teste
    best_name = max(results, key=lambda k: results[k]["test_f1_macro"])
    best = fitted[best_name]
    print(f"\n[MELHOR MODELO] {best_name}")

    _plot_model_comparison(comp)
    _plot_best_model(best, best_name, X_te, y_te)
    _plot_permutation_importance(best, best_name, X_te, y_te)

    # Comparacao honesta: quanto a NASA ja "resolveu" via koi_score?
    leakage_note = _leakage_baseline(df)

    payload = {
        "n_treino": int(len(X_tr)), "n_teste": int(len(X_te)),
        "classes": list(best.classes_),
        "modelos": results, "melhor_modelo": best_name,
        "baseline_leakage_koi_score": leakage_note,
    }
    (OUT / "metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Relatorio textual do melhor modelo
    rep = classification_report(y_te, best.predict(X_te), digits=3)
    (OUT / "classification_report.txt").write_text(
        f"Melhor modelo: {best_name}\n\n{rep}\n", encoding="utf-8")
    print("\nRelatorio de classificacao (melhor modelo):\n", rep)
    return payload


# ---------------------------------------------------------------------------
# 4. GRAFICOS DE AVALIACAO
# ---------------------------------------------------------------------------
def _plot_model_comparison(comp: pd.DataFrame) -> None:
    m = comp.melt(id_vars="Modelo",
                  value_vars=["Acuracia", "F1 macro", "AUC (OvR)"],
                  var_name="Metrica", value_name="Valor")
    plt.figure(figsize=(9, 5))
    ax = sns.barplot(data=m, x="Modelo", y="Valor", hue="Metrica")
    for c in ax.containers:
        ax.bar_label(c, fmt="%.2f", fontsize=8)
    plt.ylim(0, 1.05)
    plt.title("Comparacao de desempenho dos modelos (conjunto de teste)")
    plt.xticks(rotation=10)
    savefig("06_comparacao_modelos.png")


def _plot_best_model(best, name: str, X_te, y_te) -> None:
    pred = best.predict(X_te)
    labels = list(best.classes_)

    # Matriz de confusao normalizada por linha (recall por classe)
    cm = confusion_matrix(y_te, pred, labels=labels, normalize="true")
    plt.figure(figsize=(6.5, 5.5))
    sns.heatmap(cm, annot=True, fmt=".2f", cmap="Blues",
                xticklabels=labels, yticklabels=labels, cbar_kws={"shrink": .8})
    plt.title(f"Matriz de confusao normalizada\n{name}")
    plt.xlabel("Previsto"); plt.ylabel("Real")
    savefig("07_matriz_confusao.png")

    # Curvas ROC one-vs-rest
    try:
        proba = best.predict_proba(X_te)
        yb = label_binarize(y_te, classes=labels)
        plt.figure(figsize=(7, 6))
        for i, cls in enumerate(labels):
            fpr, tpr, _ = roc_curve(yb[:, i], proba[:, i])
            auc_i = roc_auc_score(yb[:, i], proba[:, i])
            plt.plot(fpr, tpr, lw=2, label=f"{cls} (AUC={auc_i:.3f})")
        plt.plot([0, 1], [0, 1], "k--", lw=1)
        plt.title(f"Curvas ROC (One-vs-Rest) - {name}")
        plt.xlabel("Taxa de falsos positivos"); plt.ylabel("Taxa de verdadeiros positivos")
        plt.legend(loc="lower right")
        savefig("08_curvas_roc.png")
    except Exception as e:
        print("  (ROC ignorada:", e, ")")


def _plot_permutation_importance(best, name: str, X_te, y_te) -> None:
    print("  calculando importancia por permutacao (pode levar ~30s)...")
    r = permutation_importance(best, X_te, y_te, n_repeats=10,
                               random_state=RNG, scoring="f1_macro", n_jobs=-1)
    imp = pd.Series(r.importances_mean, index=FEATURES).sort_values()
    plt.figure(figsize=(8, 6.5))
    sns.barplot(x=imp.values, y=[PRETTY.get(c, c) for c in imp.index],
                color="#4c72b0")
    plt.title(f"Importancia por permutacao (queda em F1 macro)\n{name}")
    plt.xlabel("Queda media em F1 macro ao embaralhar a variavel")
    savefig("09_importancia_features.png")
    imp.sort_values(ascending=False).to_csv(OUT / "feature_importance.csv",
                                            header=["importancia"])


def _leakage_baseline(df: pd.DataFrame) -> dict:
    """Demonstra o porque de excluir koi_score: ele sozinho ja separa
    quase perfeitamente confirmados de falsos positivos."""
    sub = df.dropna(subset=["koi_score"])
    sub = sub[sub["koi_disposition"].isin(["CONFIRMED", "FALSE POSITIVE"])]
    if len(sub) < 50:
        return {}
    pred = np.where(sub["koi_score"] >= 0.5, "CONFIRMED", "FALSE POSITIVE")
    acc = accuracy_score(sub["koi_disposition"], pred)
    return {"descricao": "Regra trivial koi_score>=0.5 (CONFIRMED vs FALSE POSITIVE)",
            "acuracia": float(round(acc, 4)), "n": int(len(sub))}


# ---------------------------------------------------------------------------
def main() -> None:
    df = load_data()
    eda(df)
    evaluate(df)
    print("\nAnalise concluida. Veja figures/ e outputs/.")


if __name__ == "__main__":
    main()
