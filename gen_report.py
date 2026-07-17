#!/usr/bin/env python3
"""
iris-report: gerador de relatório de turno SOC em PDF.
Uso: python3 gen_report.py <dados.json>
"""

import json
import os
import sys
from datetime import datetime, timedelta
from fpdf import FPDF

def s(text):
    return str(text).encode('latin-1', 'replace').decode('latin-1')

def load_data(path):
    with open(path) as f:
        return json.load(f)

def expand_path(p):
    return os.path.expanduser(str(p))

DEFAULT_PALETTE = {
    'primary':    (171,   0,  40),
    'background': ( 13,  13,  13),
    'text':       ( 13,  13,  13),
    'white':      (255, 255, 255),
    'light':      (245, 245, 245),
    'muted':      (110, 110, 110),
    'dim':        (170, 170, 170),
    'red_bg':     (255, 242, 244),
    'green':      ( 40, 120,  70),
    'blue_m':     ( 60, 100, 140),
    'blue_l':     ( 40,  70, 100),
}

DEFAULT_ANALYST_COLORS = [
    (60,  180, 100),
    (60,  120, 200),
    (230, 150,  40),
    (160,  90, 210),
    (200,  80,  80),
    (40,  160, 160),
]

DISPOSITION_LABELS = {
    'true_positive_without_impact': 'Verdadeiro Positivo sem impacto',
    'true_positive_with_impact':    'Verdadeiro Positivo com impacto',
    'false_positive':               'Falso Positivo',
    'legitimate':                   'Legitimo',
    'unknown':                      'Desconhecido',
}

DISPOSITION_ORDER = [
    'true_positive_without_impact',
    'true_positive_with_impact',
    'legitimate',
    'unknown',
    'false_positive',
]

DISPOSITION_COLORS = {
    'true_positive_without_impact': (40, 120, 70),
    'true_positive_with_impact':    (200, 60, 60),
    'legitimate':                   (60, 100, 140),
    'unknown':                      (40, 70, 100),
    'false_positive':               (171, 0, 40),
}

SLA_GREEN  = (50, 180, 90)
SLA_YELLOW = (220, 160, 30)
SLA_RED    = (190, 55, 55)


class ReportPDF(FPDF):
    def __init__(self, data, palette):
        super().__init__(orientation='P', unit='mm', format='A4')
        self.data = data
        self.P    = palette
        self.set_auto_page_break(auto=False)
        self.set_margins(12, 12, 12)

    def header(self):
        self.set_fill_color(*self.P['primary'])
        self.rect(0, 0, 210, 2, 'F')
        self.set_xy(14, 4)
        self.set_font('Courier', '', 6)
        self.set_text_color(*self.P['muted'])
        org   = self.data.get('org_name', 'SOC')
        label = self.data.get('period_label', '')
        self.cell(0, 4, s(f'{org}  |  Relatorio de Turno  |  {label}'), 0, 0, 'C')
        self.set_font('Courier', '', 6)
        self.cell(20, 4, s(f'pg {self.page_no()}'), 0, 0, 'R')

    def footer(self):
        self.set_y(-10)
        self.set_font('Courier', '', 6)
        self.set_text_color(*self.P['dim'])
        gen = self.data.get('generated_at', '')[:16].replace('T', ' ')
        self.cell(0, 4, s(f'Gerado em {gen}  |  iris-report  |  github.com/bunnyiesart/iris-report'), 0, 0, 'C')

    def divider(self, label):
        self.set_font('Courier', 'B', 6)
        self.set_text_color(*self.P['muted'])
        self.cell(0, 4, s(label), 0, 1)
        self.set_draw_color(*self.P['dim'])
        self.set_line_width(0.2)
        self.line(14, self.get_y() + 1, 196, self.get_y() + 1)
        self.ln(4)

    def bar_row(self, label, value, max_val, color=None,
                label_w=50, bar_x=70, bar_w=108, font_size=8):
        col = color or self.P['primary']
        y = self.get_y()
        self.set_font('Courier', '', font_size)
        self.set_text_color(*self.P['muted'])
        self.cell(label_w, 6, s(label), 0, 0)
        if max_val > 0:
            filled = max(1, int((value / max_val) * bar_w))
            self.set_fill_color(*col)
            self.rect(bar_x, y + 2, filled, 3, 'F')
            self.set_fill_color(*self.P['light'])
            self.rect(bar_x + filled, y + 2, bar_w - filled, 3, 'F')
        self.set_xy(bar_x + bar_w + 3, y)
        self.set_font('Courier', 'B', font_size)
        self.set_text_color(*self.P['text'])
        self.cell(12, 6, s(str(value)), 0, 1)

    def _calendar(self, by_day, color):
        PT_WD = ['SEG', 'TER', 'QUA', 'QUI', 'SEX', 'SAB', 'DOM']

        try:
            start = datetime.fromisoformat(self.data['period_start'])
            end   = datetime.fromisoformat(self.data['period_end'])
        except Exception:
            return

        days = []
        d = start
        while d <= end:
            days.append(d)
            d += timedelta(days=1)

        if not days:
            return

        P       = self.P
        n       = len(days)
        box_w   = min(32, 182 / n)
        box_h   = 28
        gap     = 1.5
        total_w = n * box_w + (n - 1) * gap
        x0      = (210 - total_w) / 2
        y0      = self.get_y() + 2

        self.divider('CALENDARIO DO TURNO')
        y0 = self.get_y()

        for i, day in enumerate(days):
            bx     = x0 + i * (box_w + gap)
            day_n  = str(day.day)
            count  = by_day.get(day_n, 0)
            worked = count > 0
            wd_lbl = PT_WD[day.weekday()]

            # Fundo do dia
            if worked:
                self.set_fill_color(*color)
            else:
                self.set_fill_color(*P['light'])
            self.rect(bx, y0, box_w, box_h, 'F')

            # Indicador de atividade — linha colorida no topo do box
            if worked:
                self.set_fill_color(*P['primary'])
                self.rect(bx, y0, box_w, 1.5, 'F')

            # Dia da semana
            self.set_xy(bx, y0 + 2.5)
            self.set_font('Courier', 'B', 5.5)
            self.set_text_color(*(P['white'] if worked else P['dim']))
            self.cell(box_w, 4, s(wd_lbl), 0, 1, 'C')

            # Número do dia (grande)
            self.set_x(bx)
            self.set_font('Helvetica', 'B', 15 if worked else 12)
            self.set_text_color(*(P['white'] if worked else P['dim']))
            self.cell(box_w, 10, s(day_n), 0, 1, 'C')

            # Contagem
            self.set_x(bx)
            if worked:
                self.set_font('Courier', 'B', 6.5)
                self.set_text_color(*P['white'])
                self.cell(box_w, 5, s(str(count)), 0, 0, 'C')
            else:
                self.set_font('Courier', '', 6)
                self.set_text_color(*P['dim'])
                self.cell(box_w, 5, s('—'), 0, 0, 'C')

        self.set_y(y0 + box_h + 6)

    def analyst_page(self, analyst):
        self.add_page()

        color = tuple(analyst.get('color', DEFAULT_ANALYST_COLORS[0]))
        m     = analyst
        P     = self.P

        # Barra lateral na cor do analista + linha vermelha no topo
        self.set_fill_color(*color)
        self.rect(0, 0, 4, 297, 'F')
        self.set_fill_color(*P['primary'])
        self.rect(4, 0, 206, 2, 'F')

        # Nome
        self.set_xy(14, 16)
        self.set_font('Helvetica', 'B', 26)
        self.set_text_color(*P['text'])
        self.cell(0, 11, s(m.get('display_name', m.get('login', ''))), 0, 1)

        self.set_x(14)
        self.set_font('Courier', '', 7.5)
        self.set_text_color(*P['muted'])
        parts = filter(None, [m.get('login',''), m.get('days_label',''), m.get('shift_label','')])
        self.cell(0, 5, s('  ·  '.join(parts)), 0, 1)

        self.set_draw_color(*P['dim'])
        self.set_line_width(0.2)
        self.line(14, self.get_y() + 2, 196, self.get_y() + 2)
        self.ln(7)

        if m.get('total', 0) == 0:
            self.set_font('Helvetica', '', 9)
            self.set_text_color(*P['muted'])
            self.cell(0, 10, s('Sem casos atribuidos neste periodo.'), 0, 1, 'C')
            return

        # ── Numeros grandes + stats ──────────────────────────────────────────
        y_stats = self.get_y()

        self.set_xy(14, y_stats)
        self.set_font('Helvetica', 'B', 48)
        self.set_text_color(*color)
        self.cell(52, 18, s(str(m.get('total', 0))), 0, 0)

        self.set_xy(14, y_stats + 18)
        self.set_font('Courier', '', 6.5)
        self.set_text_color(*P['muted'])
        self.cell(52, 4, s('casos fechados'), 0, 1)

        stat_items = [
            ('MEDIANA',   m.get('median', '-')),
            ('MODA',      m.get('mode',   '-')),
            ('MEDIA',     m.get('mean',   '-')),
        ]
        sx = 72
        for lbl, val in stat_items:
            self.set_xy(sx, y_stats + 1)
            self.set_font('Courier', 'B', 5.5)
            self.set_text_color(*P['muted'])
            self.cell(36, 4, s(lbl), 0, 1)
            self.set_x(sx)
            self.set_font('Helvetica', 'B', 15)
            self.set_text_color(*P['text'])
            self.cell(36, 9, s(val), 0, 1)
            self.set_x(sx)
            self.set_font('Courier', '', 5.5)
            self.set_text_color(*P['dim'])
            self.cell(36, 4, s('resolucao'), 0, 0)
            sx += 40

        self.set_y(y_stats + 28)

        # ── SLA ─────────────────────────────────────────────────────────────
        sla = m.get('sla')
        if sla:
            u15 = sla.get('under_15', 0)
            u30 = sla.get('under_30', 0)
            o30 = sla.get('over_30', 0)
            tot = u15 + u30 + o30 or 1

            self.ln(3)
            self.divider('SLA  —  TEMPO DE RESOLUCAO')

            bx, bw, bh = 14, 182, 6
            y0 = self.get_y()
            for cnt, col in [(u15, SLA_GREEN), (u30, SLA_YELLOW), (o30, SLA_RED)]:
                w = (cnt / tot) * bw
                if w > 0:
                    self.set_fill_color(*col)
                    self.rect(bx, y0, w, bh, 'F')
                bx += w
            self.ln(bh + 3)

            lx = 14
            for cnt, col, lbl in [(u15, SLA_GREEN, '<15 min'), (u30, SLA_YELLOW, '15-30 min'), (o30, SLA_RED, '>30 min')]:
                pct = cnt / tot * 100
                yl = self.get_y()
                self.set_fill_color(*col)
                self.rect(lx, yl + 1.5, 3, 3, 'F')
                self.set_xy(lx + 5, yl)
                self.set_font('Courier', '', 7)
                self.set_text_color(*P['muted'])
                self.cell(18, 5, s(lbl), 0, 0)
                self.set_font('Courier', 'B', 7)
                self.set_text_color(*P['text'])
                self.cell(22, 5, s(f'{cnt}  ({pct:.0f}%)'), 0, 0)
                lx += 62
            self.ln(10)

        # ── Calendário ──────────────────────────────────────────────────────
        by_day = m.get('by_day', {})
        self._calendar(by_day, color)

        # Rodape da pagina
        self.set_y(-16)
        self.set_x(14)
        self.set_font('Courier', '', 6)
        self.set_text_color(*P['dim'])
        org   = self.data.get('org_name', 'SOC')
        label = self.data.get('period_label', '')
        self.cell(0, 4, s(f'{org}  ·  {label}  ·  iris-report'), 0, 0, 'R')


def build_resumo(pdf, data, P):
    """Capa + overview numa unica pagina."""
    pdf.add_page()

    # Bloco escuro do topo
    pdf.set_fill_color(*P['background'])
    pdf.rect(0, 0, 210, 52, 'F')
    pdf.set_fill_color(*P['primary'])
    pdf.rect(0, 2, 5, 52, 'F')

    org   = data.get('org_name', 'SOC')
    label = data.get('period_label', '')
    total_closed = data.get('total_closed', 0)
    total_open   = data.get('total_open', 0)

    pdf.set_xy(14, 7)
    pdf.set_font('Courier', 'B', 7)
    pdf.set_text_color(*P['primary'])
    pdf.cell(0, 5, s(f'{org}   |   RELATORIO DE TURNO   |   {label}'), 0, 1)

    pdf.set_x(14)
    pdf.set_font('Courier', 'B', 42)
    pdf.set_text_color(*P['white'])
    pdf.cell(58, 20, s(str(total_closed)), 0, 0)

    pdf.set_font('Courier', 'B', 10)
    pdf.set_xy(72, 16)
    pdf.set_text_color(*P['white'])
    pdf.cell(0, 5, s('CASOS PROCESSADOS'), 0, 1)

    by_day = data.get('by_day', {})
    day_str = '   |   '.join(f'Dia {d}: {n}' for d, n in sorted(by_day.items()))
    pdf.set_xy(72, 23)
    pdf.set_font('Courier', '', 7)
    pdf.set_text_color(170, 170, 170)
    pdf.cell(0, 4, s(day_str), 0, 1)

    pdf.set_xy(14, 40)
    pdf.set_font('Courier', '', 6.5)
    pdf.set_text_color(150, 150, 150)
    if total_open > 0:
        pdf.set_text_color(255, 120, 120)
        pdf.set_font('Courier', 'B', 6.5)
        pdf.cell(0, 4, s(f'{total_open} CASO(S) EM ABERTO'), 0, 1)
    else:
        pdf.cell(0, 4, s('SEM CASOS EM ABERTO'), 0, 1)

    pdf.set_y(58)

    # ── Volume por dia ───────────────────────────────────────────────────────
    analysts = data.get('analysts', [])
    days_sorted = sorted(by_day.items())
    if days_sorted:
        pdf.set_font('Courier', 'B', 6)
        pdf.set_text_color(*P['muted'])
        pdf.cell(0, 4, s('VOLUME POR DIA'), 0, 1)
        pdf.set_draw_color(*P['dim'])
        pdf.set_line_width(0.2)
        pdf.line(14, pdf.get_y() + 1, 196, pdf.get_y() + 1)
        pdf.ln(4)

        max_day = max(v for _, v in days_sorted)
        for day, cnt in days_sorted:
            pdf.bar_row(f'Dia {day}', cnt, max_day,
                        label_w=30, bar_x=46, bar_w=130, font_size=8)
        pdf.ln(4)

    # ── Carga por analista ───────────────────────────────────────────────────
    pdf.set_font('Courier', 'B', 6)
    pdf.set_text_color(*P['muted'])
    pdf.cell(0, 4, s('CARGA POR ANALISTA'), 0, 1)
    pdf.set_draw_color(*P['dim'])
    pdf.set_line_width(0.2)
    pdf.line(14, pdf.get_y() + 1, 196, pdf.get_y() + 1)
    pdf.ln(4)

    max_a = max((a.get('total', 0) for a in analysts), default=1)
    for a in analysts:
        color = tuple(a.get('color', DEFAULT_ANALYST_COLORS[0]))
        pdf.bar_row(a.get('login', ''), a.get('total', 0), max_a,
                    color=color, label_w=50, bar_x=66, bar_w=112, font_size=8)
    pdf.ln(4)

    # ── Disposicao ───────────────────────────────────────────────────────────
    pdf.set_font('Courier', 'B', 6)
    pdf.set_text_color(*P['muted'])
    pdf.cell(0, 4, s('DISPOSICAO'), 0, 1)
    pdf.set_draw_color(*P['dim'])
    pdf.set_line_width(0.2)
    pdf.line(14, pdf.get_y() + 1, 196, pdf.get_y() + 1)
    pdf.ln(4)

    disp       = data.get('disposition', {})
    total_disp = sum(disp.values()) or 1
    bx, bw, bh = 14, 182, 7
    y_seg = pdf.get_y()
    x_cur = bx
    segs = [(k, disp.get(k, 0)) for k in DISPOSITION_ORDER if disp.get(k, 0) > 0]
    for k, cnt in segs:
        w = (cnt / total_disp) * bw
        pdf.set_fill_color(*DISPOSITION_COLORS.get(k, P['primary']))
        pdf.rect(x_cur, y_seg, w, bh, 'F')
        x_cur += w
    pdf.ln(bh + 3)

    lx = 14
    for i, (k, cnt) in enumerate(segs):
        pct = cnt / total_disp * 100
        yl  = pdf.get_y()
        pdf.set_fill_color(*DISPOSITION_COLORS.get(k, P['primary']))
        pdf.rect(lx, yl + 1.5, 3, 3, 'F')
        pdf.set_xy(lx + 5, yl)
        pdf.set_font('Courier', '', 7)
        pdf.set_text_color(*P['muted'])
        pdf.cell(42, 5, s(DISPOSITION_LABELS.get(k, k)), 0, 0)
        pdf.set_font('Courier', 'B', 7)
        pdf.set_text_color(*P['text'])
        pdf.cell(20, 5, s(f'{cnt}  {pct:.0f}%'), 0, 0)
        lx += 62
        if (i + 1) % 3 == 0:
            pdf.ln(6)
            lx = 14
    pdf.ln(8)

    # ── Casos em aberto ──────────────────────────────────────────────────────
    open_cases = data.get('open_cases', [])
    if open_cases:
        pdf.set_font('Courier', 'B', 6)
        pdf.set_text_color(*P['muted'])
        pdf.cell(0, 4, s(f'CASOS EM ABERTO  ({len(open_cases)})'), 0, 1)
        pdf.set_draw_color(*P['dim'])
        pdf.set_line_width(0.2)
        pdf.line(14, pdf.get_y() + 1, 196, pdf.get_y() + 1)
        pdf.ln(4)

        col_ws = [18, 22, 118, 30]
        hdrs   = ['CASO', 'DATA', 'NOME', 'ANALISTA']
        pdf.set_font('Courier', 'B', 6.5)
        pdf.set_text_color(*P['white'])
        pdf.set_fill_color(*P['background'])
        for h, w in zip(hdrs, col_ws):
            pdf.cell(w, 5, s(h), 0, 0, 'L', True)
        pdf.ln()

        for i, c in enumerate(open_cases):
            bg = P['red_bg'] if i % 2 == 0 else P['white']
            pdf.set_fill_color(*bg)
            pdf.set_font('Courier', '', 7)
            pdf.set_text_color(*P['text'])
            case_id = f'#{c.get("case_id","")}' if c.get('case_id') else ''
            date    = c.get('initial_date', '')[:10]
            name    = c.get('name', '')[:60]
            owner   = c.get('owner', '')
            pdf.cell(col_ws[0], 6, s(case_id), 'B', 0, 'L', True)
            pdf.cell(col_ws[1], 6, s(date),    'B', 0, 'C', True)
            pdf.cell(col_ws[2], 6, s(name),    'B', 0, 'L', True)
            pdf.cell(col_ws[3], 6, s(owner),   'B', 1, 'L', True)


def build_palette(data):
    P = dict(DEFAULT_PALETTE)
    for k, v in data.get('palette', {}).items():
        if k in P and isinstance(v, list) and len(v) == 3:
            P[k] = tuple(v)
    return P


def assign_colors(analysts, cfg_colors):
    cmap = {k: tuple(v) for k, v in (cfg_colors or {}).items()}
    idx  = 0
    for a in analysts:
        login = a.get('login', '')
        if 'color' in a and isinstance(a['color'], list):
            a['color'] = tuple(a['color'])
        elif login in cmap:
            a['color'] = cmap[login]
        else:
            a['color'] = DEFAULT_ANALYST_COLORS[idx % len(DEFAULT_ANALYST_COLORS)]
            idx += 1
    return analysts


def main():
    if len(sys.argv) < 2:
        print('Uso: python3 gen_report.py <dados.json>', file=sys.stderr)
        sys.exit(1)

    data     = load_data(sys.argv[1])
    P        = build_palette(data)
    analysts = assign_colors(data.get('analysts', []), data.get('analyst_colors'))

    # Filtra analistas sem casos
    analysts_ativos = [a for a in analysts if a.get('total', 0) > 0]

    pdf = ReportPDF(data, P)
    pdf.set_title(s(f"Relatorio de Turno – {data.get('period_label', '')}"))

    build_resumo(pdf, data, P)

    for analyst in analysts_ativos:
        pdf.analyst_page(analyst)

    out = expand_path(data.get('output_path', f'~/Desktop/SOC_Relatorio_{data.get("period_label","")}.pdf'))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    pdf.output(out)
    print(f'Salvo: {out}')


if __name__ == '__main__':
    main()
