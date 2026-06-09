"""
04_build_slides.py
==================
Gera a apresentacao em PowerPoint (report/Apresentacao_Global_Solution.pptx)
usando python-pptx, reaproveitando as figuras de figures/ e metricas de
outputs/metrics.json.

Uso:
    python src/04_build_slides.py
"""
import json
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
OUT = ROOT / "outputs"
PPTX = ROOT / "report" / "Apresentacao_Global_Solution.pptx"
metrics = json.loads((OUT / "metrics.json").read_text(encoding="utf-8"))

NAVY = RGBColor(0x1F, 0x4E, 0x79)
BLUE = RGBColor(0x2E, 0x6D, 0xA4)
GRAY = RGBColor(0x44, 0x44, 0x44)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xEA, 0xF0, 0xF7)

prs = Presentation()
prs.slide_width = Inches(13.333)   # 16:9
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]


def slide():
    return prs.slides.add_slide(BLANK)


def box(s, l, t, w, h):
    tb = s.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    return tb, tf


def para(tf, text, size=18, color=GRAY, bold=False, bullet=False,
         align=PP_ALIGN.LEFT, space_after=6, first=False):
    pr = tf.paragraphs[0] if first else tf.add_paragraph()
    pr.alignment = align
    pr.space_after = Pt(space_after)
    run = pr.add_run()
    run.text = ("• " + text) if bullet else text
    f = run.font
    f.size = Pt(size); f.bold = bold; f.color.rgb = color
    f.name = "Calibri"
    return pr


def band(s, color=NAVY, h=Inches(1.15)):
    """Faixa de titulo no topo."""
    shp = s.shapes.add_shape(1, 0, 0, SW, h)  # 1 = rectangle
    shp.fill.solid(); shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def title_band(s, text, num=None):
    band(s)
    _, tf = box(s, Inches(0.5), Inches(0.18), Inches(12.3), Inches(0.8))
    t = text if num is None else f"{num}.  {text}"
    para(tf, t, size=28, color=WHITE, bold=True, first=True,
         align=PP_ALIGN.LEFT)


def pic_fit(s, name, l, t, max_w, max_h):
    """Adiciona imagem ajustada dentro de uma caixa max_w x max_h, centralizada."""
    from PIL import Image as PILImage
    path = FIG / name
    try:
        iw, ih = PILImage.open(path).size
    except Exception:
        # fallback: usa proporcao padrao
        iw, ih = 1300, 900
    ratio = ih / iw
    w = max_w
    h = Emu(int(w * ratio))
    if h > max_h:
        h = max_h
        w = Emu(int(h / ratio))
    off_l = l + Emu(int((max_w - w) / 2))
    off_t = t + Emu(int((max_h - h) / 2))
    s.shapes.add_picture(str(path), off_l, off_t, w, h)


# =====================================================================
# SLIDE 1 — CAPA
# =====================================================================
s = slide()
shp = s.shapes.add_shape(1, 0, 0, SW, SH)
shp.fill.solid(); shp.fill.fore_color.rgb = NAVY; shp.line.fill.background()
shp.shadow.inherit = False
_, tf = box(s, Inches(0.9), Inches(1.7), Inches(11.5), Inches(3.5))
para(tf, "Global Solution — IA & Machine Learning", size=20, color=LIGHT, bold=True, first=True)
para(tf, "Exoplanetas Kepler: confirmado, candidato ou falso positivo?",
     size=36, color=WHITE, bold=True, space_after=18)
para(tf, "Classificacao de Kepler Objects of Interest (KOI) com dados do NASA Exoplanet Archive",
     size=18, color=LIGHT)
_, tf2 = box(s, Inches(0.9), Inches(5.6), Inches(11.5), Inches(1.3))
para(tf2, "Vinicius Monteiro Araujo — RM 555088     |     Guilherme Oliveira — RM 555180",
     size=18, color=WHITE, bold=True, first=True)
para(tf2, "Dataset: Opcao 1 — Exoplanetas (Kepler / tabela cumulative)", size=14, color=LIGHT)

# =====================================================================
# SLIDE 2 — PROBLEMA / PERGUNTA
# =====================================================================
s = slide()
title_band(s, "O problema e a pergunta", 1)
_, tf = box(s, Inches(0.7), Inches(1.5), Inches(12), Inches(5.5))
para(tf, "Contexto", size=22, color=BLUE, bold=True, first=True)
para(tf, "A missao Kepler detectou milhares de sinais de transito. Nem todo sinal e planeta: "
         "muitos sao falsos positivos (binarias eclipsantes, ruido, contaminacao).", size=18, bullet=True)
para(tf, "Confirmar cada candidato custa tempo de telescopio e analise humana — recursos caros.",
     size=18, bullet=True)
para(tf, "", size=6)
para(tf, "Nossa pergunta", size=22, color=BLUE, bold=True)
para(tf, "Usando APENAS caracteristicas observacionais (transito + estrela hospedeira), da para "
         "classificar um KOI como CONFIRMED, CANDIDATE ou FALSE POSITIVE?", size=20, bullet=True, bold=True)
para(tf, "E quais variaveis mais ajudam a separar essas classes?", size=20, bullet=True, bold=True)
para(tf, "", size=6)
para(tf, "Por que importa: um modelo assim prioriza candidatos promissores e sinaliza provaveis "
         "falsos positivos — apoio direto a triagem (vetting) de exoplanetas.", size=16, color=BLUE)

# =====================================================================
# SLIDE 3 — DATASET
# =====================================================================
s = slide()
title_band(s, "O dataset", 2)
_, tf = box(s, Inches(0.7), Inches(1.5), Inches(7), Inches(5.5))
para(tf, "NASA Exoplanet Archive — tabela cumulative", size=20, color=BLUE, bold=True, first=True)
para(tf, "9.564 Kepler Objects of Interest", size=18, bullet=True)
para(tf, "Features de transito/planeta: periodo, duracao, profundidade, raio, "
         "temperatura, insolacao, SNR, impacto...", size=16, bullet=True)
para(tf, "Features da estrela: temperatura efetiva, log g, raio, magnitude", size=16, bullet=True)
para(tf, "Alvo: koi_disposition (3 classes)", size=16, bullet=True)
para(tf, "", size=8)
para(tf, "Limitacoes", size=18, color=BLUE, bold=True)
para(tf, "Vies de selecao (Kepler favorece planetas grandes/proximos), incerteza "
         "observacional e rotulo que evolui no tempo.", size=15, bullet=True)
pic_fit(s, "01_distribuicao_classes.png", Inches(7.9), Inches(1.6), Inches(5.0), Inches(4.8))
_, tfc = box(s, Inches(7.9), Inches(6.5), Inches(5.0), Inches(0.6))
para(tfc, "Classes desbalanceadas → usamos F1 macro e acuracia balanceada.",
     size=12, color=GRAY, align=PP_ALIGN.CENTER, first=True)

# =====================================================================
# SLIDE 4 — CUIDADO COM LEAKAGE (destaque)
# =====================================================================
s = slide()
title_band(s, "Cuidado-chave: vazamento de rotulo (leakage)", 3)
lk = metrics.get("baseline_leakage_koi_score", {})
_, tf = box(s, Inches(0.7), Inches(1.6), Inches(12), Inches(5))
para(tf, "A tabela traz koi_score e flags koi_fpflag_* — mas elas JA SAO a resposta do vetting da NASA.",
     size=20, bold=True, first=True)
para(tf, "", size=8)
# caixa de destaque
hl = s.shapes.add_shape(1, Inches(1.5), Inches(3.0), Inches(10.3), Inches(1.5))
hl.fill.solid(); hl.fill.fore_color.rgb = LIGHT; hl.line.color.rgb = BLUE
hl.shadow.inherit = False
htf = hl.text_frame; htf.word_wrap = True
htf.vertical_anchor = MSO_ANCHOR.MIDDLE
acc = lk.get("acuracia", 0) * 100
para(htf, f"Uma regra trivial 'koi_score >= 0.5' acerta {acc:.1f}% (confirmado x falso positivo).",
     size=20, color=NAVY, bold=True, align=PP_ALIGN.CENTER, first=True)
para(htf, "Usar essas colunas seria 'colar' a resposta!", size=18, color=BLUE, align=PP_ALIGN.CENTER)
_, tf2 = box(s, Inches(0.7), Inches(4.9), Inches(12), Inches(2))
para(tf2, "Por isso EXCLUIMOS koi_score e koi_fpflag_* das features.", size=20, bold=True, color=BLUE, first=True)
para(tf2, "O modelo aprende a FISICA do problema, nao a copiar o pipeline da NASA. "
          "Isso torna o resultado honesto e cientificamente interpretavel.", size=17, bullet=True)

# =====================================================================
# SLIDE 5 — EDA
# =====================================================================
s = slide()
title_band(s, "O que os dados mostram (EDA)", 4)
pic_fit(s, "04_distribuicoes_por_classe.png", Inches(0.4), Inches(1.4), Inches(8.0), Inches(5.7))
_, tf = box(s, Inches(8.6), Inches(1.6), Inches(4.4), Inches(5.3))
para(tf, "Padroes por classe", size=20, color=BLUE, bold=True, first=True)
para(tf, "Falsos positivos tendem a 'raios planetarios' maiores — tipico de binarias "
         "eclipsantes que imitam planetas gigantes.", size=16, bullet=True)
para(tf, "SNR do transito tem perfis distintos entre as classes.", size=16, bullet=True)
para(tf, "Confirmados ocupam regioes de raio/periodo mais 'planetarias'.", size=16, bullet=True)
para(tf, "", size=8)
para(tf, "Essas diferencas sao a base intuitiva da separabilidade que os modelos exploram.",
     size=16, color=BLUE, bold=True)

# =====================================================================
# SLIDE 6 — MODELOS / RESULTADOS
# =====================================================================
s = slide()
title_band(s, "Modelos e resultados", 5)
_, tf = box(s, Inches(0.7), Inches(1.4), Inches(12), Inches(0.9))
para(tf, "Tres tecnicas comparadas com validacao cruzada estratificada (5-fold) + teste de 25%:",
     size=18, first=True)
# tabela de metricas
mods = metrics["modelos"]
rows = 1 + len(mods); cols = 5
tbl_shape = s.shapes.add_table(rows, cols, Inches(0.7), Inches(2.3), Inches(8.0), Inches(2.4))
tbl = tbl_shape.table
hdr = ["Modelo", "Acuracia", "Bal. acc", "F1 macro", "AUC (OvR)"]
for j, h in enumerate(hdr):
    c = tbl.cell(0, j); c.text = h
    c.fill.solid(); c.fill.fore_color.rgb = NAVY
    pr = c.text_frame.paragraphs[0]; pr.font.size = Pt(15); pr.font.bold = True
    pr.font.color.rgb = WHITE
for i, (name, m) in enumerate(mods.items(), start=1):
    vals = [name, f"{m['test_accuracy']:.3f}", f"{m['test_balanced_accuracy']:.3f}",
            f"{m['test_f1_macro']:.3f}", f"{m['test_auc_ovr_macro']:.3f}"]
    best = name == metrics["melhor_modelo"]
    for j, v in enumerate(vals):
        c = tbl.cell(i, j); c.text = v
        pr = c.text_frame.paragraphs[0]; pr.font.size = Pt(14)
        pr.font.bold = best
        if best:
            c.fill.solid(); c.fill.fore_color.rgb = LIGHT
bm = mods[metrics["melhor_modelo"]]
_, tf2 = box(s, Inches(0.7), Inches(5.0), Inches(8.0), Inches(2.2))
para(tf2, f"Melhor modelo: {metrics['melhor_modelo']}", size=20, color=BLUE, bold=True, first=True)
para(tf2, f"Acuracia {bm['test_accuracy']*100:.0f}%  •  F1 macro {bm['test_f1_macro']:.2f}  "
          f"•  AUC {bm['test_auc_ovr_macro']:.2f}", size=18, bullet=True)
para(tf2, "Ensembles batem o baseline linear (F1 0,61) → relacoes nao-lineares importam.",
     size=16, bullet=True)
pic_fit(s, "06_comparacao_modelos.png", Inches(8.7), Inches(1.5), Inches(4.4), Inches(5.6))

# =====================================================================
# SLIDE 7 — AVALIACAO (matriz + importancia)
# =====================================================================
s = slide()
title_band(s, "Avaliacao e interpretacao", 6)
pic_fit(s, "07_matriz_confusao.png", Inches(0.4), Inches(1.4), Inches(6.2), Inches(5.6))
pic_fit(s, "09_importancia_features.png", Inches(6.9), Inches(1.4), Inches(6.2), Inches(5.6))
_, tf = box(s, Inches(0.4), Inches(6.95), Inches(12.6), Inches(0.5))
para(tf, "CONFIRMED x FALSE POSITIVE separam bem (F1≈0,84). CANDIDATE e o gargalo (≈0,57) — classe "
         "ambigua por definicao. Variaveis decisivas: SNR do transito e raio planetario.",
     size=14, color=GRAY, align=PP_ALIGN.CENTER, first=True)

# =====================================================================
# SLIDE 8 — DISCUSSAO: custo do erro
# =====================================================================
s = slide()
title_band(s, "Qual erro custa mais?", 7)
_, tf = box(s, Inches(0.7), Inches(1.6), Inches(12), Inches(5))
para(tf, "Os dois erros tem custos diferentes numa aplicacao real:", size=20, bold=True, first=True)
para(tf, "Deixar passar um FALSO POSITIVO → desperdicio de tempo de telescopio.", size=18, bullet=True)
para(tf, "Descartar um PLANETA REAL → perda cientifica irreversivel.", size=18, bullet=True)
para(tf, "", size=8)
para(tf, "Por isso usamos as probabilidades (ROC/AUC), nao so a classe prevista:", size=18, color=BLUE, bold=True)
para(tf, "o limiar de decisao pode ser calibrado conforme o custo de cada erro.", size=18, bullet=True)
para(tf, "", size=8)
para(tf, "O modelo e uma FERRAMENTA DE PRIORIZACAO, nao um veredito final.", size=20, color=BLUE, bold=True)

# =====================================================================
# SLIDE 9 — CONCLUSAO
# =====================================================================
s = slide()
title_band(s, "Conclusao", 8)
_, tf = box(s, Inches(0.7), Inches(1.7), Inches(12), Inches(5))
para(tf, "Da para classificar KOIs usando SO observaveis fisicos — sem 'colar' a resposta do vetting.",
     size=20, bullet=True, first=True)
para(tf, "Confirmados x falsos positivos sao separados com F1 ≈ 0,84.", size=20, bullet=True)
para(tf, "A classe candidata e dificil — e isso e cientificamente esperado (sinais ainda nao decididos).",
     size=20, bullet=True)
para(tf, "SNR e raio planetario sao as variaveis-chave, com leitura fisica clara.", size=20, bullet=True)
para(tf, "", size=10)
para(tf, "Valor pratico: priorizar candidatos para observacao, com consciencia de incerteza, "
         "desbalanceamento e risco de leakage.", size=18, color=BLUE, bold=True)
_, tff = box(s, Inches(0.7), Inches(6.6), Inches(12), Inches(0.7))
para(tff, "Obrigado!  Codigo, notebook e relatorio em PDF disponiveis no repositorio do projeto.",
     size=16, color=BLUE, bold=True, align=PP_ALIGN.CENTER, first=True)

prs.save(str(PPTX))
print(f"Apresentacao salva em {PPTX} ({len(prs.slides._sldIdLst)} slides)")
