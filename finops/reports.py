from collections import defaultdict
from decimal import Decimal
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from .core import issues, money, rank, select, total

SOURCE = "FOCUS Sample Data 1.0  /  FinOps Foundation  /  CC BY 4.0  /  Valores em USD"
LINK = "https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS-Sample-Data/tree/main/FOCUS-1.0"


def excel(provider="", service=""):
    rows, alerts = select(provider, service)
    f = BytesIO()
    wb = Workbook()
    wb.remove(wb.active)

    def sheet(name, headers, items):
        s = wb.create_sheet(name)
        s.append(headers)
        for c in s[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="0B4247")
        s.row_dimensions[1].height = 24
        for row in items:
            s.append(list(row))
        for col in s.columns:
            s.column_dimensions[get_column_letter(col[0].column)].width = min(
                48, max(15, max(len(str(c.value or "")) for c in col) + 3)
            )
            for cell in col[1:]:
                if isinstance(cell.value, (float, Decimal)):
                    cell.number_format = "#,##0.00####;[Red](#,##0.00####);0.00"
                elif cell.data_type == "f":
                    cell.data_type = "s"
        s.freeze_panes = "B2"
        s.auto_filter.ref = s.dimensions

    sheet(
        "Resumo",
        ["Indicador", "Valor"],
        [
            ["Escopo", f"{provider or 'Todos'} / {service or 'Todos'}"],
            ["Linhas", total(rows, "entries")],
            ["Faturado", total(rows, "billed")],
            ["Uso positivo", total(rows, "positive_use")],
            ["Créditos", total(rows, "credit")],
            ["Uso positivo sem tags", total(rows, "missing_tags")],
            ["Alertas", len(alerts)],
            ["Fonte", SOURCE],
            ["URL", LINK],
            ["Licença", "https://creativecommons.org/licenses/by/4.0/"],
            ["Alterações", "Agregação, triagem e detecção de anomalias"],
            ["Limites", "Períodos distintos. 227 linhas sem moeda excluídas."],
            ["Triagem", "Sinais sobrepostos. Não some exposições."],
            [
                "Histórico",
                "Janela anterior de sete dias observados quando disponíveis.",
            ],
            ["Dados", "Célula vazia indica ausência de informação."],
        ],
    )
    sheet("Serviços", ["Provedor", "Serviço", "Uso positivo USD"], rank(rows))
    for name, items in [
        ("Diário", rows),
        ("Sinais", list(issues(rows))),
        ("Anomalias", alerts),
    ]:
        if items:
            sheet(name, list(items[0]), (r.values() for r in items))
        else:
            sheet(name, ["Resultado"], [["Sem ocorrências"]])
    wb.save(f)
    return f.getvalue()


def pdf(provider="", service=""):
    rows, alerts = select(provider, service)
    f = BytesIO()
    c = Canvas(f, pagesize=A4)
    c.setTitle("FinOps | Relatório executivo")
    ink = "#123237"
    teal = "#086D66"
    muted = "#49666B"

    def tx(x, y, v, size=10, bold=False, color=ink, right=False):
        c.setFillColor(HexColor(color))
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        (c.drawRightString if right else c.drawString)(x, y, str(v))

    def box(x, y, w, h, fill):
        c.setFillColor(HexColor(fill))
        c.roundRect(x, y, w, h, 7, stroke=0, fill=1)

    def page(n, title):
        tx(37, 797, "FOCUS   /   FINOPS INTELLIGENCE", 10, True, teal)
        tx(556, 797, f"RELATÓRIO EXECUTIVO    /    0{n}", 9, True, muted, True)
        tx(37, 749, title, 24, True)
        tx(
            37,
            726,
            f"{provider or 'Todos os provedores'}   /   {service or 'Todos os serviços'}"[
                :92
            ],
            10,
            False,
            muted,
        )
        tx(37, 40, SOURCE, 8, False, muted)
        tx(556, 40, "Abrir base original", 8, True, teal, True)
        c.linkURL(LINK, (465, 32, 560, 52))

    def para(y, text):
        for line in simpleSplit(text, "Helvetica", 10, 510):
            tx(38, y, line, 10, False, muted)
            y -= 14
        return y

    def fmt(k):
        return money(total(rows, k))

    page(1, "Custos de tecnologia")
    for i, (name, value) in enumerate(
        [
            ("Faturamento líquido", fmt("billed")),
            ("Uso positivo", fmt("positive_use")),
            ("Créditos", fmt("credit")),
        ]
    ):
        x = 37 + i * 176
        box(x, 637, 167, 66, "#E7F4F0")
        tx(x + 9, 679, name, 10, False, muted)
        tx(x + 9, 652, value, 15, True)
    periods = defaultdict(set)
    for r in rows:
        periods[r["provider"]].add(r["day"])
    tx(37, 608, "Cobertura observada", 14, True)
    for i, (p, dates) in enumerate(periods.items()):
        y = 584 - 18 * i
        tx(38, y, p, 10, True)
        tx(175, y, f"{min(dates)}  a  {max(dates)}   /   {len(dates)} dias")
        tx(
            556,
            y,
            money(total([r for r in rows if r["provider"] == p], "billed")),
            10,
            True,
            teal,
            True,
        )
    para(
        503,
        "A amostra reúne janelas diferentes. Use o agregado como total dos registros, sem projetar um mês comum. O faturamento inclui créditos, ajustes e outras cobranças. O uso positivo soma somente cobranças de uso acima de zero.",
    )
    tx(37, 440, "Principais serviços por uso positivo", 14, True)
    ranked = rank(rows)
    for i, (p, s, v) in enumerate(ranked[:7]):
        y = 414 - 27 * i
        tx(38, y, (p + " / " + s)[:46], 9)
        box(292, y - 2, 145, 8, "#EDF2F0")
        if v:
            box(292, y - 2, max(2, 145 * float(v / ranked[0][2])), 8, teal)
        tx(556, y, money(v), 9, True, ink, True)
    tx(37, 211, "Prioridades de gestão", 14, True)
    y = para(
        186,
        f"1. Revisar {ranked[0][1]}, principal serviço por uso positivo ({money(ranked[0][2])}). Um cenário hipotético de redução de 10% neste serviço equivale a {money(ranked[0][2] * Decimal('.10'))}, antes de créditos e compromissos.",
    )
    y = para(
        y - 9,
        f"2. Validar a alocação de {fmt('missing_tags')} em consumo sem tags. A falta de classificação não comprova desperdício.",
    )
    para(
        y - 9,
        f"3. Conferir {fmt('unused_cost')} de custo efetivo informado em compromissos marcados como não usados. Validar preços com o contrato e a fatura.",
    )
    c.showPage()
    page(2, "Auditoria e variações")
    for i, (label, val) in enumerate(
        [
            ("Repetições candidatas", total(rows, "repeats")),
            ("Uso positivo com custo efetivo zero", total(rows, "zero_effective")),
            ("Excesso bruto sobre custo contratado positivo", fmt("excess")),
            ("Ajustes registrados", total(rows, "adjustments")),
            (
                "Diferença lista menos contrato em pares válidos",
                fmt("price_gap") if total(rows, "matched_list") else "N/D",
            ),
        ]
    ):
        y = 688 - i * 25
        tx(38, y, label)
        tx(556, y, val, 10, True, teal, True)
    para(
        551,
        "Os sinais podem se sobrepor. Identificadores anonimizados, créditos ou regras de alocação podem explicar as diferenças. Reconciliar com os documentos originais antes de agir.",
    )
    tx(37, 494, f"Alertas de consumo   /   {len(alerts)} ocorrências", 14, True)
    tx(38, 465, "Dia e serviço", 9, True, muted)
    tx(444, 465, "Uso", 9, True, muted, True)
    tx(556, 465, "Desvio", 9, True, muted, True)
    for i, a in enumerate(alerts[:8]):
        y = 442 - 24 * i
        tx(38, y, (a["day"] + "  /  " + a["provider"] + "  /  " + a["service"])[:61], 9)
        tx(444, y, money(a["cost"]), 9, False, ink, True)
        tx(556, y, money(a["delta"]), 9, True, teal, True)
    if not alerts:
        para(437, "Sem alerta neste recorte. Verifique se há histórico suficiente.")
    tx(37, 224, "Como interpretar", 14, True)
    y = para(
        199,
        "Isolation Forest por provedor. Treino nos dez primeiros dias observados, avaliação posterior. O desvio usa a média dos dias disponíveis nos sete dias anteriores. Sem validação por incidentes reais, os alertas orientam a investigação.",
    )
    y = para(
        y - 10,
        "A base completa contém 227 registros sem moeda, excluídos do agregado em USD. Os custos efetivos e contratados têm lacunas. O relatório utiliza a base pública anonimizada FOCUS 1.0, agrupada e analisada nesta aplicação.",
    )
    para(y - 10, "Licença CC BY 4.0   /   https://creativecommons.org/licenses/by/4.0/")
    c.showPage()
    c.save()
    return f.getvalue()


if __name__ == "__main__":
    Path("out/FinOps-Executivo.pdf").write_bytes(pdf())
    Path("out/FinOps-Auditoria.xlsx").write_bytes(excel())
