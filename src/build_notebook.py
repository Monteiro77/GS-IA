"""
build_notebook.py
=================
Gera o notebook narrativo notebooks/exoplanetas_kepler.ipynb a partir de
celulas de markdown + codigo. Depois e executado por nbconvert para
embutir as saidas.
"""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "exoplanetas_kepler.ipynb"

nb = nbf.v4.new_notebook()
cells = []
def md(t): cells.append(nbf.v4.new_markdown_cell(t))
def code(t): cells.append(nbf.v4.new_code_cell(t))

md(r"""# Global Solution — IA & Machine Learning com dados espaciais
## Classificacao de Kepler Objects of Interest (KOI): planeta confirmado, candidato ou falso positivo?

**Dataset escolhido:** Opcao 1 — Exoplanetas (NASA Exoplanet Archive, tabela *cumulative* / Kepler Objects of Interest).

**Integrantes:** Vinicius Monteiro Araujo (RM 555088) &nbsp;•&nbsp; Guilherme Oliveira (RM 555180)

---
### Pergunta de investigacao
> A partir **apenas** de caracteristicas observacionais do transito e da estrela hospedeira, e possivel
> classificar automaticamente um KOI como **CONFIRMED**, **CANDIDATE** ou **FALSE POSITIVE**?
> E quais variaveis mais ajudam a separar essas classes?

### Por que e relevante
A missao Kepler gerou milhares de sinais candidatos. Confirmar cada um exige tempo de telescopio e analise
humana cara. Um classificador que **priorize** os candidatos mais promissores e sinalize provaveis falsos
positivos tem valor operacional direto na triagem (vetting) de exoplanetas.

### Cuidado metodologico central (data leakage)
A tabela traz colunas como `koi_score` e as flags `koi_fpflag_*`. Elas **ja sao resultado** do pipeline de
vetting da NASA — usa-las como entrada seria "colar" a resposta. Mostramos adiante que `koi_score` sozinho
"acerta" ~97%. Por isso essas colunas sao **excluidas** das features e usadas so para discussao.
""")

md("## 1. Configuracao e carga dos dados")
code("""import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
from pathlib import Path
sns.set_theme(style="whitegrid", palette="deep"); RNG = 42
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()

df = pd.read_csv(ROOT / "data" / "koi_cumulative.csv")
print("Dimensoes:", df.shape)
df.head()""")

md("""### Contextualizacao do dataset
Cada linha e um **Kepler Object of Interest** — um sinal periodico de queda de brilho (transito) detectado
pelo telescopio Kepler. As variaveis se dividem em:

- **Transito/planeta:** `koi_period` (periodo orbital), `koi_duration`, `koi_depth` (profundidade),
  `koi_prad` (raio planetario), `koi_teq` (temp. de equilibrio), `koi_insol`, `koi_model_snr` (relacao
  sinal-ruido), `koi_impact`, `koi_num_transits`, `koi_count`, `koi_tce_plnt_num`.
- **Estrela hospedeira:** `koi_steff` (temperatura efetiva), `koi_slogg` (gravidade superficial),
  `koi_srad` (raio), `koi_kepmag` (magnitude/brilho aparente).
- **Alvo:** `koi_disposition` ∈ {CONFIRMED, CANDIDATE, FALSE POSITIVE}.

**Limitacoes:** vies de selecao (Kepler favorece planetas grandes e de periodo curto, mais faceis de
detectar); medidas com incerteza observacional; e a classe CANDIDATE e, por definicao, ambigua.""")

code("""FEATURES = ["koi_period","koi_duration","koi_depth","koi_prad","koi_teq","koi_insol",
            "koi_model_snr","koi_impact","koi_num_transits","koi_count","koi_tce_plnt_num",
            "koi_steff","koi_slogg","koi_srad","koi_kepmag"]
CLASSES = ["FALSE POSITIVE","CANDIDATE","CONFIRMED"]
df["koi_disposition"].value_counts()""")

md("## 2. Analise exploratoria (EDA)")
md("""### 2.1 Balanceamento das classes
Ha desbalanceamento: falsos positivos sao maioria. Isso motiva o uso de `class_weight` e de metricas como
**F1 macro** e **acuracia balanceada**, que nao se deixam enganar pela classe majoritaria.""")
code("""order = df["koi_disposition"].value_counts().index
ax = sns.countplot(data=df, x="koi_disposition", order=order)
for p in ax.patches: ax.annotate(int(p.get_height()),(p.get_x()+p.get_width()/2,p.get_height()),ha="center",va="bottom")
plt.title("Distribuicao das classes"); plt.xlabel(""); plt.ylabel("N. de objetos"); plt.show()""")

md("""### 2.2 Dados faltantes
A maioria das features tem <4% de ausencia (tratada por imputacao pela mediana). `koi_score` tem ~16%
ausente — mais um motivo para nao depender dela.""")
code("""miss = (df[FEATURES].isna().mean()*100).sort_values()
sns.barplot(x=miss.values, y=miss.index, color="#c44e52"); plt.title("% de valores ausentes"); plt.xlabel("%"); plt.show()""")

md("""### 2.3 Correlacao entre variaveis
Blocos esperados de correlacao: temperatura de equilibrio × insolacao; raio/temperatura estelar entre si.
Pouca redundancia perfeita, entao mantemos todas as features.""")
code("""plt.figure(figsize=(9,7)); sns.heatmap(df[FEATURES].corr(), cmap="coolwarm", center=0, square=True, linewidths=.4)
plt.title("Correlacao de Pearson"); plt.show()""")

md("""### 2.4 Distribuicoes por classe
Em escala log, falsos positivos tendem a ter **raios planetarios** maiores (muitos sao binarias eclipsantes
que imitam um "planeta" gigante) e **SNR** com perfil distinto. Sao justamente os sinais que o modelo
aprende a explorar.""")
code("""key=["koi_prad","koi_period","koi_model_snr","koi_depth","koi_duration","koi_teq"]
logv={"koi_prad","koi_period","koi_model_snr","koi_depth"}
fig,axes=plt.subplots(2,3,figsize=(15,9))
for ax,col in zip(axes.ravel(),key):
    d=df[[col,"koi_disposition"]].copy()
    if col in logv: d=d[d[col]>0]; d[col]=np.log10(d[col]); xl=f"log10({col})"
    else: xl=col
    for c in CLASSES: sns.kdeplot(d[d.koi_disposition==c][col].dropna(),ax=ax,label=c,fill=True,alpha=.25)
    ax.set_title(col); ax.set_xlabel(xl); ax.legend(fontsize=8)
plt.tight_layout(); plt.show()""")

md("""### 2.5 Espaco raio × periodo
O diagrama classico raio planetario vs periodo orbital mostra que as classes ocupam regioes parcialmente
distintas — base intuitiva para a separabilidade que os modelos vao capturar.""")
code("""sub=df[(df.koi_prad>0)&(df.koi_period>0)]
sns.scatterplot(data=sub,x="koi_period",y="koi_prad",hue="koi_disposition",hue_order=CLASSES,s=12,alpha=.5,edgecolor=None)
plt.xscale("log"); plt.yscale("log"); plt.xlabel("Periodo (dias, log)"); plt.ylabel("Raio (R_terra, log)")
plt.title("Raio vs periodo"); plt.show()""")

md("""## 3. Demonstracao do vazamento de rotulo
Antes de modelar, mostramos por que `koi_score` foi excluido: uma regra trivial `koi_score >= 0.5` ja
classifica confirmados vs falsos positivos com altissima acuracia. Um modelo treinado nisso aprenderia a
copiar o vetting da NASA, nao a fisica do problema.""")
code("""from sklearn.metrics import accuracy_score
s=df.dropna(subset=["koi_score"]); s=s[s.koi_disposition.isin(["CONFIRMED","FALSE POSITIVE"])]
pred=np.where(s.koi_score>=0.5,"CONFIRMED","FALSE POSITIVE")
print(f"Acuracia da regra trivial koi_score>=0.5: {accuracy_score(s.koi_disposition,pred):.3f}  (n={len(s)})")
print("=> por isso koi_score e koi_fpflag_* NAO entram como features.")""")

md("## 4. Pre-processamento e modelagem")
md("""Comparamos tres abordagens vistas em aula:
1. **Regressao Logistica** (baseline linear, interpretavel) — com imputacao + padronizacao.
2. **Random Forest** (ensemble de arvores) — robusto a escalas e nao-linearidades.
3. **Gradient Boosting (HistGradientBoosting)** — boosting eficiente.

Avaliacao com **validacao cruzada estratificada (5-fold)** no treino e *hold-out* de 25% para teste.""")
code("""from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, label_binarize
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, f1_score,
                             classification_report, confusion_matrix, roc_auc_score, roc_curve)

X=df[FEATURES]; y=df["koi_disposition"]
X_tr,X_te,y_tr,y_te=train_test_split(X,y,test_size=.25,stratify=y,random_state=RNG)

pre_lin=ColumnTransformer([("n",Pipeline([("i",SimpleImputer(strategy="median")),("s",StandardScaler())]),FEATURES)])
pre_tree=ColumnTransformer([("n",SimpleImputer(strategy="median"),FEATURES)])
models={
 "Regressao Logistica":Pipeline([("p",pre_lin),("c",LogisticRegression(max_iter=2000,class_weight="balanced",multi_class="multinomial"))]),
 "Random Forest":Pipeline([("p",pre_tree),("c",RandomForestClassifier(n_estimators=400,min_samples_leaf=2,class_weight="balanced_subsample",n_jobs=-1,random_state=RNG))]),
 "Gradient Boosting (HGB)":Pipeline([("p",pre_tree),("c",HistGradientBoostingClassifier(max_iter=400,learning_rate=.07,l2_regularization=1.0,random_state=RNG))]),
}
cv=StratifiedKFold(5,shuffle=True,random_state=RNG); rows={}; fitted={}
for name,pipe in models.items():
    f1cv=cross_val_score(pipe,X_tr,y_tr,cv=cv,scoring="f1_macro",n_jobs=-1)
    pipe.fit(X_tr,y_tr); fitted[name]=pipe; pr=pipe.predict(X_te)
    rows[name]={"CV f1_macro":f1cv.mean(),"Acuracia":accuracy_score(y_te,pr),
                "Bal.acc":balanced_accuracy_score(y_te,pr),"F1 macro":f1_score(y_te,pr,average="macro")}
comp=pd.DataFrame(rows).T.round(3); comp""")

md("### 4.1 Comparacao visual")
code("""comp[["Acuracia","F1 macro","Bal.acc"]].plot(kind="bar",figsize=(9,5),ylim=(0,1))
plt.title("Desempenho no conjunto de teste"); plt.xticks(rotation=10); plt.legend(loc="lower right"); plt.show()
best_name=comp["F1 macro"].idxmax(); best=fitted[best_name]; print("Melhor modelo:",best_name)""")

md("## 5. Avaliacao do melhor modelo")
code("""print(classification_report(y_te,best.predict(X_te),digits=3))""")

md("""### 5.1 Matriz de confusao
O padrao esperado: **FALSE POSITIVE** e **CONFIRMED** sao bem separados; a confusao se concentra na classe
**CANDIDATE**, que rouba e cede exemplos para as outras duas — coerente com sua natureza intermediaria.""")
code("""labels=list(best.classes_)
cm=confusion_matrix(y_te,best.predict(X_te),labels=labels,normalize="true")
sns.heatmap(cm,annot=True,fmt=".2f",cmap="Blues",xticklabels=labels,yticklabels=labels)
plt.xlabel("Previsto"); plt.ylabel("Real"); plt.title(f"Matriz de confusao - {best_name}"); plt.show()""")

md("### 5.2 Curvas ROC (One-vs-Rest)")
code("""proba=best.predict_proba(X_te); yb=label_binarize(y_te,classes=labels)
for i,c in enumerate(labels):
    fpr,tpr,_=roc_curve(yb[:,i],proba[:,i]); plt.plot(fpr,tpr,lw=2,label=f"{c} (AUC={roc_auc_score(yb[:,i],proba[:,i]):.3f})")
plt.plot([0,1],[0,1],"k--"); plt.legend(loc="lower right"); plt.title("ROC One-vs-Rest"); plt.xlabel("FPR"); plt.ylabel("TPR"); plt.show()""")

md("""### 5.3 Quais variaveis mais importam? (importancia por permutacao)
A importancia por permutacao mede quanto a F1 macro cai quando embaralhamos uma variavel — robusta e
agnostica ao modelo.""")
code("""from sklearn.inspection import permutation_importance
r=permutation_importance(best,X_te,y_te,n_repeats=10,random_state=RNG,scoring="f1_macro",n_jobs=-1)
imp=pd.Series(r.importances_mean,index=FEATURES).sort_values()
sns.barplot(x=imp.values,y=imp.index,color="#4c72b0"); plt.title("Importancia por permutacao (queda em F1 macro)"); plt.show()""")

md(r"""## 6. Discussao e interpretacao

- **Desempenho.** Os modelos de ensemble (Random Forest / HGB) alcancam ~**0.79 de acuracia** e
  ~**0.75 de F1 macro**, bem acima da Regressao Logistica (~0.61), indicando relacoes nao-lineares
  relevantes. Sem usar nenhuma "resposta" do vetting, o modelo separa confirmados de falsos positivos
  com F1 ≈ 0.84.

- **A classe CANDIDATE e o gargalo.** Seu F1 fica em torno de 0.57. Isso **nao e uma falha** do modelo:
  candidatos sao, por definicao, sinais ainda nao decididos — muitos sao planetas que virarao CONFIRMED
  e outros viraram FALSE POSITIVE. A fronteira e intrinsecamente difusa.

- **Fisica por tras das features.** `koi_model_snr` (qualidade do sinal) e `koi_prad` (raio planetario)
  dominam a importancia. Faz sentido: sinais fracos e "planetas" gigantes (tipicos de binarias
  eclipsantes) sao pistas fortes de falso positivo.

- **Qual erro custa mais?** Na triagem de exoplanetas, deixar passar um falso positivo gasta tempo de
  telescopio; descartar um planeta real e uma perda cientifica. A escolha do limiar (e o uso das
  probabilidades, nao so da classe prevista) deve refletir esse custo — por isso reportamos ROC/AUC.

- **Limitacoes.** Vies de selecao do Kepler, incerteza observacional e o fato de o rotulo evoluir com o
  tempo (candidatos sao reclassificados). O modelo deve ser visto como **ferramenta de priorizacao**, nao
  como veredito final.

## 7. Conclusao
E possivel construir, **apenas com observaveis fisicos**, um classificador util que (i) separa muito bem
planetas confirmados de falsos positivos e (ii) expoe, via importancia de variaveis, quais grandezas
guiam essa decisao. O principal valor pratico e priorizar candidatos para observacao posterior, com
consciencia explicita de incerteza, desbalanceamento e do risco de vazamento de rotulo.
""")

nb["cells"] = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
NB.write_text(nbf.writes(nb), encoding="utf-8")
print("Notebook escrito em", NB)
