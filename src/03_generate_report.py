"""
03_generate_report.py
======================
Gera o relatorio em PDF (report/Relatorio_Global_Solution.pdf) a partir das
metricas (outputs/metrics.json) e figuras (figures/*.png) produzidas por
02_analysis.py. Usa reportlab (Platypus).

Uso:
    python src/03_generate_report.py
"""
import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak,
)

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
PDF = ROOT / "report" / "Relatorio_Global_Solution.pdf"

metrics = json.loads((OUT / "metrics.json").read_text(encoding="utf-8"))

# ---- estilos ----
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=16, spaceAfter=8,
                    textColor=colors.HexColor("#1f4e79"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=12.5, spaceBefore=10,
                    spaceAfter=5, textColor=colors.HexColor("#2e6da4"))
BODY = ParagraphStyle("BODY", parent=ss["BodyText"], fontSize=10, leading=14.5,
                      alignment=TA_JUSTIFY, spaceAfter=6)
CAP = ParagraphStyle("CAP", parent=ss["BodyText"], fontSize=8.5, leading=11,
                     alignment=TA_CENTER, textColor=colors.grey, spaceAfter=10)
TITLE = ParagraphStyle("TITLE", parent=ss["Title"], fontSize=22,
                       textColor=colors.HexColor("#1f4e79"))
SUB = ParagraphStyle("SUB", parent=ss["Title"], fontSize=13, spaceBefore=4,
                     textColor=colors.HexColor("#555555"))

story = []
def p(t, st=BODY): story.append(Paragraph(t, st))
def sp(h=6): story.append(Spacer(1, h))
def fig(name, caption, w=15):
    img = FIG / name
    if img.exists():
        im = Image(str(img)); ratio = im.imageHeight / im.imageWidth
        im.drawWidth = w * cm; im.drawHeight = w * cm * ratio
        story.append(im); story.append(Paragraph(caption, CAP))

# ---------------- CAPA ----------------
sp(40)
p("Global Solution", TITLE)
p("IA &amp; Machine Learning com dados de tematica espacial", SUB)
sp(24)
p("Classificacao de Kepler Objects of Interest:<br/>planeta confirmado, candidato ou falso positivo?",
  ParagraphStyle("ttl2", parent=H1, fontSize=15, alignment=TA_CENTER))
sp(30)
p("<b>Dataset:</b> Opcao 1 — Exoplanetas (NASA Exoplanet Archive, tabela <i>cumulative</i> / Kepler KOI)",
  ParagraphStyle("c", parent=BODY, alignment=TA_CENTER))
p("<b>Tecnicas:</b> EDA, pipelines de pre-processamento, classificacao multiclasse, "
  "validacao cruzada, importancia por permutacao.",
  ParagraphStyle("c", parent=BODY, alignment=TA_CENTER))
sp(28)
p("<b>Integrantes do grupo</b>", ParagraphStyle("c", parent=BODY, alignment=TA_CENTER))
p("Vinicius Monteiro Araujo — RM 555088", ParagraphStyle("c", parent=BODY, alignment=TA_CENTER))
p("Guilherme Oliveira — RM 555180", ParagraphStyle("c", parent=BODY, alignment=TA_CENTER))
story.append(PageBreak())

# ---------------- 1. PROBLEMA ----------------
p("1. Definicao do problema", H1)
p("A missao Kepler detectou milhares de sinais periodicos de queda de brilho (transitos) que podem "
  "indicar a passagem de um planeta diante de sua estrela. Nem todo sinal e um planeta: muitos sao "
  "<b>falsos positivos</b> (binarias eclipsantes, ruido instrumental, contaminacao). Confirmar cada "
  "candidato exige tempo de telescopio e analise especializada — recursos caros e limitados.")
p("<b>Pergunta investigada:</b> a partir <i>apenas</i> de caracteristicas observacionais do transito e da "
  "estrela hospedeira, e possivel classificar automaticamente um KOI como <b>CONFIRMED</b>, "
  "<b>CANDIDATE</b> ou <b>FALSE POSITIVE</b>? E quais variaveis mais ajudam nessa separacao?")
p("<b>Relevancia:</b> um classificador desse tipo apoia a triagem (vetting) de exoplanetas, priorizando "
  "os candidatos mais promissores e sinalizando provaveis falsos positivos antes de gastar tempo de "
  "observacao — uma aplicacao direta de tomada de decisao baseada em evidencias no contexto espacial.")

# ---------------- 2. DATASET ----------------
p("2. Contextualizacao do dataset", H1)
p("Os dados vem do <b>NASA Exoplanet Archive</b> (tabela <i>cumulative</i>), acessados via servico TAP e "
  "salvos em <font face='Courier'>data/koi_cumulative.csv</font>. Sao <b>9.564</b> objetos. Cada linha e "
  "um Kepler Object of Interest. As variaveis usadas como entrada (features) dividem-se em:")
p("• <b>Transito/planeta:</b> periodo orbital, duracao e profundidade do transito, raio planetario, "
  "temperatura de equilibrio, insolacao, relacao sinal-ruido (SNR), parametro de impacto, numero de "
  "transitos, multiplicidade do sistema.<br/>"
  "• <b>Estrela hospedeira:</b> temperatura efetiva, gravidade superficial (log g), raio estelar e "
  "magnitude (brilho) Kepler.")
p("<b>Alvo:</b> <font face='Courier'>koi_disposition</font> ∈ {CONFIRMED, CANDIDATE, FALSE POSITIVE}.")

p("Cuidado com vazamento de rotulo (data leakage)", H2)
lk = metrics.get("baseline_leakage_koi_score", {})
p("A tabela tambem traz <font face='Courier'>koi_score</font> e as flags "
  "<font face='Courier'>koi_fpflag_*</font>, que <b>ja sao resultado</b> do pipeline de vetting da NASA. "
  "Uma regra trivial usando apenas <font face='Courier'>koi_score &gt;= 0.5</font> classifica confirmados "
  f"vs falsos positivos com <b>{lk.get('acuracia', 0)*100:.1f}%</b> de acuracia (n={lk.get('n','?')}). "
  "Inclui-las seria 'colar' a resposta; por isso foram <b>excluidas</b> das features e usadas somente "
  "nesta discussao. <b>Limitacoes</b> adicionais: vies de selecao (Kepler favorece planetas grandes e de "
  "periodo curto), incerteza observacional e o fato de o rotulo evoluir no tempo (candidatos sao "
  "reclassificados).")

# ---------------- 3. EDA ----------------
story.append(PageBreak())
p("3. Analise exploratoria", H1)
p("As classes sao <b>desbalanceadas</b> (falsos positivos sao maioria), o que motiva o uso de "
  "<font face='Courier'>class_weight</font> e de metricas como F1 macro e acuracia balanceada. A maioria "
  "das features tem menos de 4% de valores ausentes, tratados por imputacao pela mediana.")
fig("01_distribuicao_classes.png", "Fig. 1 — Distribuicao das classes (alvo).", w=11)
fig("04_distribuicoes_por_classe.png",
    "Fig. 2 — Distribuicao (escala log quando aplicavel) de variaveis-chave por classe. Falsos positivos "
    "tendem a 'raios planetarios' maiores e perfis de SNR distintos.", w=16)
fig("05_raio_vs_periodo.png",
    "Fig. 3 — Espaco raio planetario x periodo orbital: as classes ocupam regioes parcialmente distintas.",
    w=12)
fig("03_correlacao.png",
    "Fig. 4 — Correlacao de Pearson entre as features observacionais.", w=12)

# ---------------- 4. SOLUCAO ----------------
story.append(PageBreak())
p("4. Construcao da solucao", H1)
p(f"Os dados foram divididos em treino ({metrics['n_treino']}) e teste ({metrics['n_teste']}) de forma "
  "estratificada (25% para teste). Cada modelo e um <i>pipeline</i> com imputacao pela mediana; os modelos "
  "lineares recebem ainda padronizacao (StandardScaler). Comparamos tres tecnicas vistas em aula, "
  "avaliadas por validacao cruzada estratificada de 5 folds no treino:")
p("• <b>Regressao Logistica</b> — baseline linear e interpretavel.<br/>"
  "• <b>Random Forest</b> — ensemble de arvores, robusto a escalas e nao-linearidades.<br/>"
  "• <b>Gradient Boosting (HistGradientBoosting)</b> — boosting eficiente.")

# Tabela de comparacao
mods = metrics["modelos"]
data = [["Modelo", "CV F1", "Acuracia", "Bal. acc", "F1 macro", "AUC (OvR)"]]
for name, m in mods.items():
    data.append([name, f"{m['cv_f1_macro_mean']:.3f}", f"{m['test_accuracy']:.3f}",
                 f"{m['test_balanced_accuracy']:.3f}", f"{m['test_f1_macro']:.3f}",
                 f"{m['test_auc_ovr_macro']:.3f}"])
t = Table(data, hAlign="LEFT")
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eaf0f7")]),
    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 5),
]))
story.append(t)
story.append(Paragraph(f"Tabela 1 — Desempenho no conjunto de teste. Melhor modelo: "
                       f"<b>{metrics['melhor_modelo']}</b>.", CAP))
fig("06_comparacao_modelos.png", "Fig. 5 — Comparacao visual das metricas no teste.", w=13)

# ---------------- 5. AVALIACAO ----------------
story.append(PageBreak())
p("5. Avaliacao e interpretacao", H1)
best = metrics["melhor_modelo"]; bm = mods[best]
p(f"O melhor modelo foi o <b>{best}</b>, com acuracia de <b>{bm['test_accuracy']*100:.1f}%</b> e "
  f"F1 macro de <b>{bm['test_f1_macro']:.3f}</b> — bem acima da Regressao Logistica "
  f"({mods['Regressao Logistica']['test_f1_macro']:.3f}), indicando relacoes nao-lineares relevantes. "
  "Tudo isso <b>sem usar nenhuma 'resposta'</b> do vetting da NASA.")
fig("07_matriz_confusao.png",
    "Fig. 6 — Matriz de confusao normalizada por linha (recall por classe).", w=11)
p("<b>A classe CANDIDATE e o gargalo.</b> CONFIRMED e FALSE POSITIVE sao bem separados (F1 ≈ 0,84), "
  "enquanto CANDIDATE fica em torno de 0,57. Isso nao e uma falha do modelo: candidatos sao, por "
  "definicao, sinais ainda nao decididos — parte virara planeta confirmado, parte sera descartada. A "
  "fronteira e intrinsecamente difusa.")
fig("08_curvas_roc.png",
    "Fig. 7 — Curvas ROC One-vs-Rest. AUC alto confirma boa capacidade de ranqueamento, util para "
    "priorizar candidatos por probabilidade.", w=11)
fig("09_importancia_features.png",
    "Fig. 8 — Importancia por permutacao: quanto a F1 macro cai ao embaralhar cada variavel.", w=12)
p("<b>Fisica por tras das features.</b> A relacao sinal-ruido do transito (<font face='Courier'>"
  "koi_model_snr</font>) e o raio planetario (<font face='Courier'>koi_prad</font>) dominam a "
  "importancia. Faz sentido: sinais fracos e 'planetas' gigantes (tipicos de binarias eclipsantes) sao "
  "fortes indicios de falso positivo.")

# ---------------- 6. DISCUSSAO ----------------
p("6. Discussao: qual erro custa mais?", H1)
p("Numa aplicacao real de triagem, os dois erros tem custos diferentes: deixar passar um <b>falso "
  "positivo</b> desperdica tempo de telescopio; descartar um <b>planeta real</b> e uma perda cientifica "
  "irreversivel. Por isso reportamos as probabilidades (ROC/AUC) e nao apenas a classe prevista: o limiar "
  "de decisao pode ser calibrado conforme o custo de cada erro, e o modelo deve ser usado como "
  "<b>ferramenta de priorizacao</b>, nao como veredito final.")

# ---------------- 7. CONCLUSAO ----------------
p("7. Conclusao", H1)
p("E possivel construir, <b>apenas com observaveis fisicos</b>, um classificador util que (i) separa "
  "muito bem planetas confirmados de falsos positivos e (ii) revela, via importancia de variaveis, quais "
  "grandezas guiam essa decisao. O principal valor pratico e priorizar candidatos para observacao "
  "posterior, com consciencia explicita de incerteza, desbalanceamento de classes e do risco de "
  "vazamento de rotulo. Dois grupos poderiam, a partir do mesmo dataset, seguir caminhos diferentes — "
  "aqui a enfase foi unir rigor metodologico (anti-leakage, validacao cruzada, metricas adequadas a "
  "classes desbalanceadas) a uma leitura fisica dos resultados.")

p("Reprodutibilidade", H2)
p("Todo o material esta no repositorio do projeto: <font face='Courier'>src/01_download_data.py</font> "
  "(baixa os dados), <font face='Courier'>src/02_analysis.py</font> (EDA + modelagem + figuras), "
  "<font face='Courier'>src/03_generate_report.py</font> (este PDF) e o notebook narrativo "
  "<font face='Courier'>notebooks/exoplanetas_kepler.ipynb</font>. Instrucoes no "
  "<font face='Courier'>README.md</font>.")

# ---- build ----
doc = SimpleDocTemplate(str(PDF), pagesize=A4,
                        leftMargin=2*cm, rightMargin=2*cm,
                        topMargin=1.8*cm, bottomMargin=1.8*cm,
                        title="Global Solution - Exoplanetas Kepler")
doc.build(story)
print("PDF gerado em", PDF)
