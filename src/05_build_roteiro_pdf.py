"""
05_build_roteiro_pdf.py
=======================
Gera report/Roteiro_Apresentacao.pdf: o roteiro de fala (o que dizer em cada
slide), formatado e com acentuacao correta, para imprimir/ler ao apresentar.

Uso:
    python src/05_build_roteiro_pdf.py
"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable,
)

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "report" / "Roteiro_Apresentacao.pdf"

NAVY = colors.HexColor("#1f4e79")
BLUE = colors.HexColor("#2e6da4")
LIGHT = colors.HexColor("#eaf0f7")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontSize=20, textColor=NAVY,
                    alignment=TA_CENTER, spaceAfter=4)
SUB = ParagraphStyle("SUB", parent=ss["Normal"], fontSize=11, textColor=colors.grey,
                     alignment=TA_CENTER, spaceAfter=10)
SLIDE = ParagraphStyle("SLIDE", parent=ss["Heading2"], fontSize=13, textColor=NAVY,
                       spaceBefore=12, spaceAfter=2)
TIME = ParagraphStyle("TIME", parent=ss["Normal"], fontSize=9, textColor=BLUE,
                      spaceAfter=4)
FALA = ParagraphStyle("FALA", parent=ss["BodyText"], fontSize=10.5, leading=15,
                      alignment=TA_JUSTIFY, leftIndent=10, textColor=colors.HexColor("#222222"),
                      spaceAfter=4)
NOTE = ParagraphStyle("NOTE", parent=ss["BodyText"], fontSize=9, leading=12,
                      alignment=TA_LEFT, textColor=BLUE, leftIndent=10, spaceAfter=4)
QH = ParagraphStyle("QH", parent=ss["BodyText"], fontSize=10.5, leading=14,
                    textColor=NAVY, spaceBefore=6, spaceAfter=1)
QA = ParagraphStyle("QA", parent=ss["BodyText"], fontSize=10, leading=13.5,
                    alignment=TA_JUSTIFY, leftIndent=10, spaceAfter=4)

story = []
def sp(h=6): story.append(Spacer(1, h))
def rule(): story.append(HRFlowable(width="100%", thickness=0.6, color=colors.lightgrey,
                                    spaceBefore=4, spaceAfter=4))

# ---- cabecalho ----
story.append(Paragraph("Roteiro de Apresentação", H1))
story.append(Paragraph("Global Solution — Exoplanetas Kepler (IA &amp; Machine Learning)", SUB))
story.append(Paragraph(
    "Vinícius Monteiro Araújo (RM 555088) &nbsp;•&nbsp; Guilherme Oliveira (RM 555180) "
    "&nbsp;|&nbsp; Duração: 6–8 min", SUB))
story.append(Paragraph(
    "<i>Sugestão: um apresenta os slides 1–4, o outro os slides 5–9. Falem em tom de conversa, "
    "sem ler o slide palavra por palavra.</i>", SUB))
rule()

# (titulo, tempo, [paragrafos de fala], nota_opcional)
slides = [
    ("Slide 1 — Capa", "~20s",
     ["“Boa noite. Somos o Vinícius e o Guilherme. Nosso trabalho usa Machine Learning em dados "
      "espaciais reais da NASA — o catálogo Kepler de exoplanetas. A pergunta central: dá para um "
      "modelo decidir, sozinho, se um sinal observado é um planeta confirmado, um candidato ou um "
      "falso positivo?”"], None),

    ("Slide 2 — O problema e a pergunta", "~50s",
     ["“O telescópio Kepler observou quedas no brilho de estrelas — os trânsitos, que acontecem "
      "quando um planeta passa na frente dela. Mas nem todo trânsito é planeta: muitos são binárias "
      "eclipsantes, ruído ou contaminação, ou seja, falsos positivos.”",
      "“Confirmar cada candidato exige tempo de telescópio, um recurso caro e disputado. Então nossa "
      "pergunta foi: usando só as características observáveis — do trânsito e da estrela — conseguimos "
      "classificar automaticamente entre confirmado, candidato e falso positivo? E quais variáveis "
      "mais pesam nessa decisão?”",
      "“A utilidade é direta: priorizar os candidatos mais promissores e descartar cedo os prováveis "
      "falsos positivos.”"], None),

    ("Slide 3 — O dataset", "~45s",
     ["“Usamos a tabela cumulative do NASA Exoplanet Archive: 9.564 objetos. Cada um tem "
      "características do trânsito — período orbital, profundidade, duração, raio do planeta, relação "
      "sinal-ruído — e da estrela hospedeira — temperatura, gravidade, raio e brilho.”",
      "“O alvo é a classificação em três classes. Repare no gráfico: as classes são desbalanceadas, "
      "falso positivo é maioria. Por isso não usamos só acurácia — usamos F1 macro e acurácia "
      "balanceada, que não se deixam enganar pela classe dominante.”",
      "“Limitações importantes: o Kepler tem viés de seleção (acha mais facilmente planetas grandes e "
      "próximos), as medidas têm incerteza, e o rótulo muda com o tempo.”"], None),

    ("Slide 4 — Cuidado-chave: vazamento de rótulo (leakage)  ★", "~55s",
     ["“Esse foi nosso cuidado metodológico mais importante. A tabela traz duas colunas — koi_score e "
      "as flags de falso positivo — que parecem ótimas features. Mas elas já são o resultado do "
      "processo de validação da própria NASA.”",
      "“Para provar: uma regra boba, só olhando se o koi_score é maior que 0,5, já acerta 97%. Se a "
      "gente usasse isso, o modelo não estaria aprendendo física — estaria copiando a resposta. Isso "
      "se chama data leakage, vazamento de rótulo.”",
      "“Então removemos essas colunas de propósito. Nossos resultados ficam mais modestos, mas são "
      "honestos: o modelo aprende a física do problema, não decora o gabarito.”"],
     "Dica: este slide costuma impressionar a banca — fale com confiança, é o diferencial do trabalho."),

    ("Slide 5 — O que os dados mostram (EDA)", "~45s",
     ["“Na análise exploratória já dá para ver padrões. Os falsos positivos tendem a ter ‘raios "
      "planetários’ muito maiores — porque muitos são, na verdade, duas estrelas se eclipsando, o que "
      "simula um planeta gigante. A relação sinal-ruído também se distribui de forma diferente entre "
      "as classes.”",
      "“Essas diferenças visuais são exatamente o que o modelo vai explorar para separar as classes.”"],
     None),

    ("Slide 6 — Modelos e resultados", "~55s",
     ["“Comparamos três técnicas vistas em aula: regressão logística como baseline, Random Forest e "
      "Gradient Boosting. Tudo com validação cruzada de 5 folds e um conjunto de teste separado de 25%.”",
      "“O Random Forest venceu: cerca de 79% de acurácia, F1 macro de 0,75 e AUC de 0,92. Bem acima da "
      "regressão logística, que ficou em 0,61 de F1 — o que mostra que as relações no problema são "
      "não-lineares.”",
      "“E vale lembrar: isso tudo sem usar nenhuma resposta do vetting da NASA.”"], None),

    ("Slide 7 — Avaliação e interpretação", "~50s",
     ["“A matriz de confusão, à esquerda, conta a história mais interessante: confirmado e falso "
      "positivo são muito bem separados, com F1 em torno de 0,84. Quem confunde o modelo é a classe "
      "candidato — e isso não é um defeito. Candidato é, por definição, um sinal ainda indeciso: "
      "parte vira planeta, parte é descartada. A fronteira é naturalmente difusa.”",
      "“À direita, a importância das variáveis: a relação sinal-ruído do trânsito e o raio planetário "
      "dominam. Faz todo sentido físico — sinal fraco e ‘planeta’ gigante são pistas fortes de falso "
      "positivo.”"], None),

    ("Slide 8 — Qual erro custa mais?", "~40s",
     ["“Numa aplicação real, os dois erros têm pesos diferentes. Deixar passar um falso positivo "
      "desperdiça tempo de telescópio. Mas descartar um planeta de verdade é uma perda científica que "
      "não dá para recuperar.”",
      "“Por isso reportamos as probabilidades, com curvas ROC, e não só a classe final. Assim dá para "
      "calibrar o limiar de decisão conforme o custo de cada erro. O modelo é uma ferramenta de "
      "priorização, não um juiz final.”"], None),

    ("Slide 9 — Conclusão", "~40s",
     ["“Concluindo: é possível classificar esses objetos usando só observáveis físicos, sem colar a "
      "resposta. Confirmados e falsos positivos se separam muito bem; a classe candidata é difícil, e "
      "mostramos por que isso é esperado. As variáveis-chave têm interpretação física clara.”",
      "“O valor prático é priorizar candidatos para observação, sempre conscientes da incerteza, do "
      "desbalanceamento e do risco de vazamento de rótulo. Todo o código, o notebook e o relatório "
      "estão no repositório. Obrigado!”"], None),
]

for title, t, falas, nota in slides:
    story.append(Paragraph(title, SLIDE))
    story.append(Paragraph(f"⏱ {t}", TIME))
    for f in falas:
        story.append(Paragraph(f, FALA))
    if nota:
        story.append(Paragraph(f"➤ {nota}", NOTE))
    rule()

# ---- Perguntas da banca ----
sp(6)
story.append(Paragraph("Perguntas que a banca pode fazer (e respostas)", SLIDE))
qas = [
    ("“Por que não usaram deep learning / redes neurais?”",
     "Os dados são tabulares e de tamanho moderado (~9 mil linhas). Em dados tabulares, ensembles de "
     "árvores geralmente igualam ou superam redes neurais, com menos custo e mais interpretabilidade — "
     "que era um objetivo nosso."),
    ("“Como trataram os dados faltantes?”",
     "Imputação pela mediana dentro do pipeline (aprendida só no treino, evitando vazamento). A maioria "
     "das features tinha menos de 4% de ausência."),
    ("“Por que F1 macro e não acurácia?”",
     "Porque as classes são desbalanceadas. A acurácia simples favorece a classe maioria (falso "
     "positivo); o F1 macro dá peso igual às três classes e revela que a classe candidata é o ponto fraco."),
    ("“Como melhorariam o modelo?”",
     "Engenharia de atributos físicos (ex.: razão raio planeta/estrela), ajuste fino de hiperparâmetros, "
     "calibração de probabilidades e talvez tratar o candidato como um problema de ranqueamento."),
    ("“O que é o koi_score e por que ele ‘vaza’?”",
     "É a pontuação de confiança que o próprio pipeline da NASA atribui ao decidir a disposição. Como é "
     "gerado junto com o rótulo, usá-lo como entrada é prever a resposta com a própria resposta."),
]
for q, a in qas:
    story.append(Paragraph("P: " + q, QH))
    story.append(Paragraph("R: " + a, QA))

doc = SimpleDocTemplate(str(PDF), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm,
                        topMargin=1.6*cm, bottomMargin=1.6*cm,
                        title="Roteiro de Apresentacao - Exoplanetas Kepler")
doc.build(story)
print("Roteiro PDF gerado em", PDF)
