"""
CDSCO Schedule Y report generator for Monte Carlo PBPK outputs.
"""
from __future__ import annotations

import io
import json
import shutil
import subprocess
import tempfile
import warnings
from dataclasses import dataclass

from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from jinja2 import Template
from pyparsing.exceptions import PyparsingDeprecationWarning
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas


warnings.filterwarnings("ignore", category=PyparsingDeprecationWarning)
warnings.filterwarnings("ignore", message="'.*' deprecated - use '.*'", category=PyparsingDeprecationWarning)

import matplotlib


matplotlib.use("Agg")
import matplotlib.pyplot as plt


@dataclass
class ReportConfig:
    drug_name: str
    drug_version: str
    project_name: str
    sponsor_name: str
    report_date: str
    population_profile_name: str
    dose_mg: float
    admin_route: str
    n_patients: int
    simulation_id: str
    model_version: str = "pbpk_14compartment_v0.2"
    platform_version: str = "VirtualPharma-India v0.5"


class CDSCOReportGenerator:
    """Generate CDSCO Schedule Y style reports from Monte Carlo PK outputs."""

    def generate(self, pk_result: dict, config: ReportConfig) -> bytes:
        doc = DocxDocument()
        self._set_styles(doc)
        self._add_cover_page(doc, config)
        self._add_executive_summary(doc, pk_result, config)
        self._add_methodology(doc, config)
        self._add_pk_results(doc, pk_result)
        self._add_subgroup_analysis(doc, pk_result)
        self._add_indian_population_discussion(doc, config)
        self._add_ich_e5_assessment(doc, pk_result)
        self._add_dose_recommendation(doc, pk_result, config)
        self._add_risk_flags(doc, pk_result)
        self._add_statistical_analysis(doc, pk_result)
        self._add_chart(doc, pk_result)
        self._add_cdsco_disclaimer(doc, config)

        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    def generate_pdf(self, pk_result: dict, config: ReportConfig) -> bytes:
        """Generate a PDF, preferring LibreOffice conversion with a fallback."""
        docx_bytes = self.generate(pk_result, config)
        libreoffice = shutil.which("libreoffice") or shutil.which("soffice")
        if libreoffice:
            with tempfile.TemporaryDirectory() as tmpdir:
                docx_path = f"{tmpdir}/report.docx"
                pdf_path = f"{tmpdir}/report.pdf"
                with open(docx_path, "wb") as handle:
                    handle.write(docx_bytes)
                subprocess.run(
                    [libreoffice, "--headless", "--convert-to", "pdf", "--outdir", tmpdir, docx_path],
                    check=True,
                    timeout=60,
                    capture_output=True,
                )
                with open(pdf_path, "rb") as handle:
                    return handle.read()
        return self._fallback_pdf(pk_result, config)

    def _set_styles(self, doc: DocxDocument) -> None:
        style = doc.styles["Normal"]
        style.font.name = "Arial"
        style.font.size = Pt(11)

    def _add_cover_page(self, doc: DocxDocument, config: ReportConfig) -> None:
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title.add_run("CLINICAL PHARMACOLOGY REPORT")
        run.bold = True
        run.font.size = Pt(18)
        run.font.color.rgb = RGBColor(0x1B, 0x2A, 0x4A)

        subtitle = doc.add_paragraph()
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        subtitle.add_run(
            "Physiologically-Based Pharmacokinetic (PBPK) Modeling\n"
            "Indian Population Bridging Analysis\n"
            "Schedule Y Submission Support"
        ).font.size = Pt(13)

        table = doc.add_table(rows=8, cols=2)
        table.style = "Table Grid"
        rows_data = [
            ("Drug Name", config.drug_name),
            ("Drug Version", config.drug_version),
            ("Project", config.project_name),
            ("Sponsor", config.sponsor_name),
            ("Report Date", config.report_date),
            ("Indian Population", config.population_profile_name),
            ("Simulation ID", f"{config.simulation_id[:16]}..."),
            ("Platform", config.platform_version),
        ]
        for index, (label, value) in enumerate(rows_data):
            table.rows[index].cells[0].text = label
            table.rows[index].cells[1].text = str(value)
            table.rows[index].cells[0].paragraphs[0].runs[0].bold = True

        doc.add_page_break()

    def _add_executive_summary(self, doc: DocxDocument, pk_result: dict, config: ReportConfig) -> None:
        doc.add_heading("1. EXECUTIVE SUMMARY", level=1)
        flags = pk_result.get("indian_risk_flags", [])
        highest = "CRITICAL" if any(flag["severity"] == "CRITICAL" for flag in flags) else "HIGH" if any(flag["severity"] == "HIGH" for flag in flags) else "LOW"
        summary = Template(
            "A physiologically-based pharmacokinetic (PBPK) population simulation was conducted for "
            "{{ drug_name }} in a virtual Indian population cohort (n={{ n_patients }}) using "
            "VirtualPharma-India, an in silico platform incorporating IndiGen Programme pharmacogenomic "
            "parameters and NFHS-5 physiological data. Key findings: Cmax median {{ cmax }} ug/mL "
            "(90% CI: {{ cmax_p5 }}-{{ cmax_p95 }}), AUC median {{ auc }} ug.hr/mL. "
            "Indian population risk assessment: {{ highest }}. {{ flag_count }} pharmacogenomic risk flag(s) identified."
        )
        doc.add_paragraph(
            summary.render(
                drug_name=config.drug_name,
                n_patients=config.n_patients,
                cmax=f"{pk_result.get('Cmax_median', 0):.2f}",
                cmax_p5=f"{pk_result.get('Cmax_p5', 0):.2f}",
                cmax_p95=f"{pk_result.get('Cmax_p95', 0):.2f}",
                auc=f"{pk_result.get('AUC_median', 0):.2f}",
                highest=highest,
                flag_count=len(flags),
            )
        )

    def _add_methodology(self, doc: DocxDocument, config: ReportConfig) -> None:
        doc.add_heading("2. METHODOLOGY", level=1)
        doc.add_heading("2.1 Simulation Platform", level=2)
        doc.add_paragraph(
            f"{config.platform_version} was used for all simulations. The platform employs a 14-compartment "
            "whole-body PBPK model solved using SciPy LSODA. Indian population parameters were derived from "
            "IndiGen Programme, NFHS-5, SEEK India, and ICMR diabetes prevalence datasets."
        )
        doc.add_heading("2.2 Virtual Population", level=2)
        doc.add_paragraph(
            f"A virtual Indian population of {config.n_patients} patients was generated using validated "
            "Indian distributions. CYP2C19 phenotype frequencies: PM 8%, IM 22%, NM 56%, RM 14%. "
            "NAT2 phenotype: slow 55%, intermediate 30%, rapid 15%. CYP3A5 expressor frequency: 55%. "
            "Random seed 42 supports reproducibility."
        )
        doc.add_heading("2.3 Dose and Administration", level=2)
        doc.add_paragraph(
            f"Dose: {config.dose_mg} mg, {config.admin_route} administration. "
            f"Population profile: {config.population_profile_name}."
        )

    def _add_pk_results(self, doc: DocxDocument, pk_result: dict) -> None:
        doc.add_heading("3. PHARMACOKINETIC RESULTS", level=1)
        table = doc.add_table(rows=6, cols=4)
        table.style = "Table Grid"
        headers = ["Parameter", "Median", "5th Percentile", "95th Percentile"]
        for idx, header in enumerate(headers):
            table.rows[0].cells[idx].text = header
            table.rows[0].cells[idx].paragraphs[0].runs[0].bold = True

        cmax_mean = pk_result.get("Cmax_mean") or 0
        auc_mean = pk_result.get("AUC_mean") or 0
        cv_cmax = (pk_result.get("Cmax_sd", 0) / cmax_mean * 100) if cmax_mean else 0
        cv_auc = (pk_result.get("AUC_sd", 0) / auc_mean * 100) if auc_mean else 0
        rows = [
            ["Cmax (ug/mL)", f"{pk_result.get('Cmax_median', 0):.3f}", f"{pk_result.get('Cmax_p5', 0):.3f}", f"{pk_result.get('Cmax_p95', 0):.3f}"],
            ["AUC (ug.hr/mL)", f"{pk_result.get('AUC_median', 0):.3f}", f"{pk_result.get('AUC_p5', 0):.3f}", f"{pk_result.get('AUC_p95', 0):.3f}"],
            ["T1/2 (hr)", f"{pk_result.get('T_half_median', 0):.2f}", f"{pk_result.get('T_half_p5', 0):.2f}", f"{pk_result.get('T_half_p95', 0):.2f}"],
            ["Cmax CV%", f"{cv_cmax:.1f}%", "-", "-"],
            ["AUC CV%", f"{cv_auc:.1f}%", "-", "-"],
        ]
        for row_idx, row in enumerate(rows, start=1):
            for col_idx, value in enumerate(row):
                table.rows[row_idx].cells[col_idx].text = value

        doc.add_paragraph(
            f"n = {pk_result.get('n_patients', 0)} virtual Indian patients. All results are derived from "
            "India-specific in silico PBPK simulation."
        )

    def _add_subgroup_analysis(self, doc: DocxDocument, pk_result: dict) -> None:
        doc.add_heading("4. SUBGROUP ANALYSIS - INDIAN POPULATION", level=1)
        subgroup_cmax = pk_result.get("subgroup_Cmax", {})
        subgroup_auc = pk_result.get("subgroup_AUC", {})
        if not subgroup_cmax:
            doc.add_paragraph("Subgroup data not available.")
            return

        table = doc.add_table(rows=len(subgroup_cmax) + 1, cols=4)
        table.style = "Table Grid"
        headers = ["Subgroup", "Indian Prevalence", "Median Cmax", "Median AUC"]
        for idx, header in enumerate(headers):
            table.rows[0].cells[idx].text = header
            table.rows[0].cells[idx].paragraphs[0].runs[0].bold = True

        prevalence = {
            "CYP2C19_PM": "8%",
            "CYP2C19_NM": "56%",
            "NAT2_slow": "55%",
            "NAT2_rapid": "15%",
            "CKD": "17%",
            "T2DM": "11%",
            "elderly_60plus": "~12%",
        }
        for idx, (key, cmax) in enumerate(subgroup_cmax.items(), start=1):
            table.rows[idx].cells[0].text = key.replace("_", " ")
            table.rows[idx].cells[1].text = prevalence.get(key, "Variable")
            table.rows[idx].cells[2].text = f"{cmax:.3f}" if cmax is not None else "N/A"
            auc = subgroup_auc.get(key)
            table.rows[idx].cells[3].text = f"{auc:.3f}" if auc is not None else "N/A"

    def _add_indian_population_discussion(self, doc: DocxDocument, config: ReportConfig) -> None:
        doc.add_heading("5. INDIAN POPULATION DISCUSSION", level=1)
        doc.add_paragraph(
            f"The pharmacokinetics of {config.drug_name} in the Indian population differs from Western reference populations "
            "due to pharmacogenomic and physiological factors. CYP2C19, CYP3A5, NAT2, body composition, and renal function "
            "all shift exposure distributions in Indian patients."
        )

    def _add_ich_e5_assessment(self, doc: DocxDocument, pk_result: dict) -> None:
        doc.add_heading("6. ICH E5 ETHNIC SENSITIVITY ASSESSMENT", level=1)
        flags = pk_result.get("indian_risk_flags", [])
        cmax_p95 = pk_result.get("Cmax_p95", 0)
        cmax_median = pk_result.get("Cmax_median", 1)
        variability = ((cmax_p95 / cmax_median) - 1) * 100 if cmax_median else 0

        if variability > 100 or len(flags) >= 2:
            assessment = "SIGNIFICANT ethnic sensitivity detected. Local Indian clinical pharmacology study recommended before CDSCO approval."
        elif variability > 50 or len(flags) == 1:
            assessment = "MODERATE ethnic sensitivity. Population PK sub-study in Indian patients recommended."
        else:
            assessment = "MINIMAL ethnic sensitivity. Bridging without local study may be acceptable."

        doc.add_paragraph(f"ICH E5 Assessment: {assessment}")

    def _add_dose_recommendation(self, doc: DocxDocument, pk_result: dict, config: ReportConfig) -> None:
        doc.add_heading("7. DOSE RECOMMENDATION - INDIAN POPULATION", level=1)
        doc.add_paragraph(
            pk_result.get(
                "dose_recommendation",
                f"Western approved dose of {config.dose_mg}mg appropriate for Indian population mean.",
            )
        )

        doc.add_heading("7.1 Special Population Dose Adjustments", level=2)
        table = doc.add_table(rows=5, cols=3)
        table.style = "Table Grid"
        headers = ["Subgroup", "Recommendation", "Rationale"]
        for idx, header in enumerate(headers):
            table.rows[0].cells[idx].text = header
            table.rows[0].cells[idx].paragraphs[0].runs[0].bold = True

        adjustments = [
            ["CKD (GFR 30-60 mL/min)", "Reduce dose 30-50%", "Indian CKD prevalence 17%; lower GFR increases exposure"],
            ["Geriatric (>65 yr)", "Start at 50% dose, titrate", "Age-related GFR decline and subgroup vulnerability"],
            ["CYP2C19 PM (8% Indians)", "Reduce dose 50% or use alternative", "Higher exposure and genotype-guided dosing may be needed"],
            ["NAT2 slow (55% Indians)", "Dose per NAT2 phenotype", "Accumulation risk for NAT2 substrates"],
        ]
        for row_idx, row in enumerate(adjustments, start=1):
            for col_idx, value in enumerate(row):
                table.rows[row_idx].cells[col_idx].text = value

    def _add_risk_flags(self, doc: DocxDocument, pk_result: dict) -> None:
        flags = pk_result.get("indian_risk_flags", [])
        if not flags:
            return

        doc.add_heading("8. PHARMACOVIGILANCE RISK FLAGS - INDIAN POPULATION", level=1)
        for idx, flag in enumerate(flags, start=1):
            doc.add_heading(f"8.{idx} {flag.get('flag', '')}", level=2)
            doc.add_paragraph(f"Severity: {flag.get('severity', '')}")
            doc.add_paragraph(f"Detail: {flag.get('detail', '')}")
            paragraph = doc.add_paragraph()
            run = paragraph.add_run(f"Recommended Action: {flag.get('recommendation', '')}")
            run.bold = True

    def _add_statistical_analysis(self, doc: DocxDocument, pk_result: dict) -> None:
        doc.add_heading("9. STATISTICAL ANALYSIS", level=1)
        doc.add_paragraph(
            f"Monte Carlo simulation: n={pk_result.get('n_patients', 0)} virtual Indian patients. "
            "Summary statistics include median and 5th/95th percentiles. Random seed 42 ensures reproducibility."
        )

    def _add_chart(self, doc: DocxDocument, pk_result: dict) -> None:
        cmax_distribution = pk_result.get("Cmax_distribution") or []
        if not cmax_distribution:
            return

        figure, axis = plt.subplots(figsize=(6, 3))
        axis.hist(cmax_distribution, bins=min(20, max(5, len(cmax_distribution) // 10)), color="#2453A6", alpha=0.8)
        axis.set_title("Cmax Distribution")
        axis.set_xlabel("Cmax (ug/mL)")
        axis.set_ylabel("Patient Count")

        buffer = io.BytesIO()
        figure.tight_layout()
        figure.savefig(buffer, format="png", dpi=150)
        plt.close(figure)
        buffer.seek(0)

        doc.add_heading("10. EMBEDDED CHARTS", level=1)
        doc.add_picture(buffer, width=Inches(6.0))

    def _add_cdsco_disclaimer(self, doc: DocxDocument, config: ReportConfig) -> None:
        doc.add_heading("11. REGULATORY STATEMENT", level=1)
        doc.add_paragraph(
            f"This report was generated by {config.platform_version}. Simulation ID: {config.simulation_id}. "
            f"Model version: {config.model_version}. Indian population parameters sourced from IndiGen Programme, "
            "NFHS-5, SEEK India, and ICH E5 guidance. This computational analysis is submitted as supporting "
            "evidence per CDSCO Schedule Y and ICH E5 guidelines."
        )

    def _fallback_pdf(self, pk_result: dict, config: ReportConfig) -> bytes:
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        y = height - 40

        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(40, y, "CDSCO Clinical Pharmacology Report")
        y -= 28

        pdf.setFont("Helvetica", 10)
        lines = [
            f"Drug: {config.drug_name}",
            f"Project: {config.project_name}",
            f"Report Date: {config.report_date}",
            f"Population: {config.population_profile_name}",
            f"Cmax median: {pk_result.get('Cmax_median', 0):.2f} ug/mL",
            f"AUC median: {pk_result.get('AUC_median', 0):.2f} ug.hr/mL",
            "IndiGen, Schedule Y, and ICH E5 were used in this regulatory narrative.",
            f"Dose recommendation: {pk_result.get('dose_recommendation', 'Not specified')}",
            f"Risk flags: {json.dumps(pk_result.get('indian_risk_flags', []), default=str)}",
        ]
        for line in lines:
            for wrapped in simpleSplit(line, "Helvetica", 10, width - 80):
                pdf.drawString(40, y, wrapped)
                y -= 14
                if y < 60:
                    pdf.showPage()
                    pdf.setFont("Helvetica", 10)
                    y = height - 40

        pdf.save()
        return buffer.getvalue()
