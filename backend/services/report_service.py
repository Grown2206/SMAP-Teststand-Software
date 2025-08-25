import os
from sqlalchemy.orm import Session, joinedload
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm
from jinja2.exceptions import TemplateSyntaxError
from datetime import datetime

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas

from backend.database import models
from backend.analysis import data_processor, statistics_calculator, anomaly_detector
import global_settings

REPORTS_DIR = "generated_reports"
os.makedirs(REPORTS_DIR, exist_ok=True)
LOGO_PATH = "frontend/assets/logo.png"
anomaly_detector_instance = anomaly_detector.AnomalyDetector()

class ReportCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []
        self.report_title = "Prüfbericht Dauertest"
        self.generation_time = datetime.now().strftime('%d.%m.%Y')

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_footer(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def showPage(self):
        self._saved_page_states.append(self.__dict__.copy())
        self._startPage()

    def draw_footer(self, page_count):
        self.saveState()
        self.setFont('Helvetica', 8)
        self.line(15*mm, 15*mm, 195*mm, 15*mm)
        if os.path.exists(LOGO_PATH):
            self.drawImage(LOGO_PATH, 15*mm, 5*mm, width=20*mm, height=8*mm, preserveAspectRatio=True)
        self.drawString(45*mm, 8*mm, f"{self.report_title} | {self.generation_time}")
        self.drawRightString(195*mm, 8*mm, f"Seite {self._pageNumber} von {page_count}")
        self.restoreState()

def _generate_chart(df, output_path: str):
    if df.empty: return
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, ax = plt.subplots(figsize=(12, 6))
    
    channel_colors = ['#4BACC6', '#9BBB59', '#8064A2', '#C0504D', '#F79646', '#4BACC6']
    for channel_idx, group in df.groupby('channel_index'):
        color_high = channel_colors[channel_idx % len(channel_colors)]
        color_low = channel_colors[(channel_idx + 1) % len(channel_colors)]
        ax.plot(group['cycle_number'], group['measured_time_high_ms'], label=f'Kanal {channel_idx+1} Aktiv', color=color_high, alpha=0.9)
        ax.plot(group['cycle_number'], group['measured_time_low_ms'], label=f'Kanal {channel_idx+1} Inaktiv', color=color_low, linestyle='--', alpha=0.9)

    ax.set_title('Verlauf der Schaltzeiten', fontsize=16)
    ax.set_xlabel('Zyklus', fontsize=12)
    ax.set_ylabel('Zeit (ms)', fontsize=12)
    ax.legend()
    ax.grid(True)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close(fig)

def _prepare_context(test_run_id: int, db: Session) -> dict:
    test_run = db.query(models.TestRun).options(joinedload(models.TestRun.component)).filter(models.TestRun.id == test_run_id).one()
    component = test_run.component
    df = data_processor.get_cycle_data_as_dataframe(db, test_run_id)
    
    anomalies = db.query(models.Anomaly).filter(models.Anomaly.test_run_id == test_run_id).all()
    anomaly_cycle_ids = {a.cycle_data_id for a in anomalies}
    
    cycle_data_list = []
    if not df.empty:
        for record in df.to_dict('records'):
            cycle_data_list.append({
                'cycle_number': record['cycle_number'],
                'channel_index': record.get('channel_index', 0) + 1,
                'measured_time_high_ms': f"{record['measured_time_high_ms']:.2f}",
                'measured_time_low_ms': f"{record['measured_time_low_ms']:.2f}",
                'is_anomaly': record['id'] in anomaly_cycle_ids
            })

    chart_path = os.path.join(REPORTS_DIR, f"chart_{test_run_id}.png")
    _generate_chart(df, chart_path)

    stats_list = statistics_calculator.calculate_statistics(df)
    
    stats_for_docx = stats_list[0] if stats_list else {
        "high": {"min": "N/A", "max": "N/A", "mean": "N/A", "std_dev": "N/A", "trend": "N/A"},
        "low": {"min": "N/A", "max": "N/A", "mean": "N/A", "std_dev": "N/A", "trend": "N/A"}
    }

    return {
        'test_run_id': test_run.id,
        'start_time': test_run.start_time.strftime('%d.%m.%Y %H:%M') if test_run.start_time else 'N/A',
        'end_time': test_run.end_time.strftime('%d.%m.%Y %H:%M') if test_run.end_time else 'N/A',
        'total_cycles': test_run.current_cycle or test_run.total_cycles,
        'status': test_run.status,
        'component_name': component.name,
        'serial_number': component.serial_number,
        'article_number': component.article_number or '',
        'manufacturer': component.manufacturer or '',
        'voltage': component.voltage or '',
        'current': component.current or '',
        'operating_pressure': component.operating_pressure or '',
        'stats': stats_for_docx,
        'stats_list': stats_list,
        'has_anomalies': bool(anomalies),
        'anomalies_count': len(anomalies),
        'cycle_data': cycle_data_list,
        'chart_path': chart_path,
        'generation_time': datetime.now().strftime('%d.%m.%Y um %H:%M Uhr'),
        'report_title': f"Prüfbericht für Testlauf {test_run_id}"
    }

def generate_docx_report(test_run_id: int, db: Session) -> str:
    try:
        context = _prepare_context(test_run_id, db)
        doc = DocxTemplate("report_templates/report_template.docx")
        if os.path.exists(LOGO_PATH):
            context['logo_image'] = InlineImage(doc, LOGO_PATH, width=Mm(25))
        if os.path.exists(context['chart_path']):
            context['chart_image'] = InlineImage(doc, context['chart_path'], width=Mm(150))
        else:
            context['chart_image'] = "Diagramm konnte nicht generiert werden."
        
        doc.render(context)
        output_path = os.path.join(REPORTS_DIR, f"report_{test_run_id}.docx")
        doc.save(output_path)
        return output_path
    except Exception as e:
        print(f"!!! FEHLER BEIM ERSTELLEN DES DOCX-BERICHTS: {e}")
        return None

def generate_pdf_report(test_run_id: int, db: Session) -> str:
    try:
        context = _prepare_context(test_run_id, db)
        output_path = os.path.join(REPORTS_DIR, f"report_{test_run_id}.pdf")
        doc = SimpleDocTemplate(output_path, pagesize=(210*mm, 297*mm), leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=20*mm)
        styles = getSampleStyleSheet()
        story = []
        
        story.append(Paragraph(context['report_title'], styles['h1']))
        story.append(Spacer(1, 12*mm))
        header_data = [
            [Paragraph('<b>Komponente:</b>', styles['Normal']), context['component_name'], Paragraph('<b>Testlauf ID:</b>', styles['Normal']), context['test_run_id']],
            [Paragraph('<b>Seriennummer:</b>', styles['Normal']), context['serial_number'], Paragraph('<b>Startzeit:</b>', styles['Normal']), context['start_time']],
            [Paragraph('<b>Artikelnummer:</b>', styles['Normal']), context['article_number'], Paragraph('<b>Endzeit:</b>', styles['Normal']), context['end_time']]
        ]
        story.append(Table(header_data, colWidths=[40*mm, 55*mm, 30*mm, 45*mm], style=[('VALIGN', (0,0), (-1,-1), 'TOP')]))
        story.append(Spacer(1, 8*mm))
        story.append(Paragraph("Ergebnis", styles['h2']))
        story.append(Paragraph(f"Die Prüfung wurde mit dem Status <b>{context['status']}</b> abgeschlossen.", styles['Normal']))
        story.append(Spacer(1, 8*mm))
        
        story.append(Paragraph("Statistische Auswertung", styles['h2']))
        stats_list = context['stats_list']

        if not stats_list:
            story.append(Paragraph("Keine Statistikdaten verfügbar.", styles['Normal']))
        else:
            for i, stats in enumerate(stats_list):
                story.append(Paragraph(f"<b>Kanal {stats.get('channel_index', i) + 1}</b>", styles['h3']))
                if stats and 'high' in stats and 'low' in stats:
                    stats_data = [
                        ['Kennzahl', 'Aktiv-Zeit (High)', 'Inaktiv-Zeit (Low)'],
                        ['Mittelwert', f"{stats['high'].get('mean', 'N/A')} ms", f"{stats['low'].get('mean', 'N/A')} ms"],
                        ['Minimum', f"{stats['high'].get('min', 'N/A')} ms", f"{stats['low'].get('min', 'N/A')} ms"],
                        ['Maximum', f"{stats['high'].get('max', 'N/A')} ms", f"{stats['low'].get('max', 'N/A')} ms"],
                        ['Std. Abweichung', f"{stats['high'].get('std_dev', 'N/A')}", f"{stats['low'].get('std_dev', 'N/A')}"],
                        ['Trend', f"{stats['high'].get('trend', 'N/A')}", f"{stats['low'].get('trend', 'N/A')}"]
                    ]
                    story.append(Table(stats_data, colWidths=[45*mm, 65*mm, 65*mm], style=[('BACKGROUND', (0,0), (-1,0), colors.lightgrey), ('GRID', (0,0), (-1,-1), 1, colors.black), ('ALIGN', (1,1), (-1,-1), 'CENTER')]))
                story.append(Spacer(1, 4*mm))

        story.append(Spacer(1, 8*mm))
        story.append(Paragraph("Grafische Auswertung", styles['h2']))
        if os.path.exists(context['chart_path']):
            story.append(Image(context['chart_path'], width=180*mm, height=90*mm))
        story.append(PageBreak())
        
        story.append(Paragraph("Detailtabelle der Messwerte", styles['h2']))
        table_data = [['Zyklus', 'Kanal', 'Aktiv-Zeit (ms)', 'Inaktiv-Zeit (ms)', 'Anmerkung']]
        for cycle in context['cycle_data']:
            table_data.append([cycle['cycle_number'], cycle['channel_index'], cycle['measured_time_high_ms'], cycle['measured_time_low_ms'], "Anomalie!" if cycle['is_anomaly'] else ""])
        data_table = Table(table_data, colWidths=[25*mm, 20*mm, 45*mm, 45*mm, 35*mm])
        data_table.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), colors.lightgrey), ('GRID', (0,0), (-1,-1), 0.5, colors.grey), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
        story.append(data_table)
        
        doc.build(story, canvasmaker=ReportCanvas)
        return output_path
    except Exception as e:
        print(f"!!! FEHLER BEIM ERSTELLEN DES PDF-BERICHTS: {e}")
        return None

def generate_csv_report(test_run_id: int, db: Session) -> str:
    df = data_processor.get_cycle_data_as_dataframe(db, test_run_id)
    if df.empty: return None
    
    export_df = df[['cycle_number', 'channel_index', 'measured_time_high_ms', 'measured_time_low_ms']].copy()
    export_df['channel_index'] = export_df['channel_index'] + 1
    export_df.rename(columns={
        'cycle_number': 'Zyklus',
        'channel_index': 'Kanal',
        'measured_time_high_ms': 'Aktiv-Zeit (ms)',
        'measured_time_low_ms': 'Inaktiv-Zeit (ms)'
    }, inplace=True)
    
    output_path = os.path.join(REPORTS_DIR, f"data_export_{test_run_id}.csv")
    export_df.to_csv(output_path, index=False, sep=';', decimal=',')
    return output_path
