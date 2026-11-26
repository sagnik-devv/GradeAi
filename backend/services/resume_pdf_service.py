import io
import re
import html
from typing import Dict, Any, List

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    KeepTogether
)

class ResumePDFService:
    """
    High-fidelity vector PDF generation service for GradeWise AI resumes.
    Produces selectable-text, standard A4 documents with clickable contact links,
    strict margins, and template-specific typography (Modern Pro, Minimal ATS, Dev Terminal).
    """

    @classmethod
    def generate_pdf_buffer(cls, resume_data: Dict[str, Any], template: str = "modern") -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=14 * mm,
            rightMargin=14 * mm,
            topMargin=14 * mm,
            bottomMargin=14 * mm
        )

        styles = getSampleStyleSheet()

        # Color schemes by template
        if template == "minimal":
            primary_color = colors.HexColor("#0f172a") # Slate Navy
            accent_color = colors.HexColor("#334155")
            text_color = colors.HexColor("#1e293b")
            rule_color = colors.HexColor("#cbd5e1")
            font_header = "Helvetica-Bold"
            font_body = "Helvetica"
        elif template == "technical":
            primary_color = colors.HexColor("#0369a1") # Sky / Terminal Blue
            accent_color = colors.HexColor("#0284c7")
            text_color = colors.HexColor("#0f172a")
            rule_color = colors.HexColor("#94a3b8")
            font_header = "Courier-Bold"
            font_body = "Helvetica"
        else: # Modern Pro (Default)
            primary_color = colors.HexColor("#15803d") # GradeWise Green
            accent_color = colors.HexColor("#7e22ce")  # AI Purple
            text_color = colors.HexColor("#0f172a")
            rule_color = colors.HexColor("#e2e8f0")
            font_header = "Helvetica-Bold"
            font_body = "Helvetica"

        # Custom Paragraph Styles
        name_style = ParagraphStyle(
            "ResumeName",
            parent=styles["Normal"],
            fontName=font_header,
            fontSize=20,
            leading=24,
            textColor=primary_color,
            spaceAfter=2
        )

        title_style = ParagraphStyle(
            "ResumeTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=accent_color,
            spaceAfter=5
        )

        contacts_style = ParagraphStyle(
            "ResumeContacts",
            parent=styles["Normal"],
            fontName=font_body,
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#475569"),
            spaceAfter=10
        )

        sec_header_style = ParagraphStyle(
            "ResumeSectionHeader",
            parent=styles["Normal"],
            fontName=font_header,
            fontSize=11.5,
            leading=15,
            textColor=primary_color,
            textTransform="uppercase",
            spaceBefore=8,
            spaceAfter=3
        )

        body_style = ParagraphStyle(
            "ResumeBody",
            parent=styles["Normal"],
            fontName=font_body,
            fontSize=9,
            leading=13,
            textColor=text_color,
            spaceAfter=4
        )

        bold_item_title = ParagraphStyle(
            "ResumeItemTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#0f172a")
        )

        sub_item_style = ParagraphStyle(
            "ResumeSubItem",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor("#64748b")
        )

        bullet_style = ParagraphStyle(
            "ResumeBullet",
            parent=styles["Normal"],
            fontName=font_body,
            fontSize=8.8,
            leading=12.5,
            textColor=text_color,
            leftIndent=10,
            firstLineIndent=-10,
            spaceAfter=2
        )

        story = []

        # 1. Header Information
        personal = resume_data.get("personal_info") or {}
        full_name = personal.get("full_name") or resume_data.get("full_name") or "Engineering Scholar"
        prof_title = personal.get("professional_title") or resume_data.get("title") or "Software Development Engineer"

        story.append(Paragraph(cls._sanitize(full_name), name_style))
        story.append(Paragraph(cls._sanitize(prof_title), title_style))

        # Clickable Contacts Row
        contact_parts = []
        email = personal.get("email")
        phone = personal.get("phone")
        loc = personal.get("location")
        linkedin = personal.get("linkedin") or personal.get("linkedin_url")
        github = personal.get("github") or personal.get("github_url")
        portfolio = personal.get("portfolio") or personal.get("portfolio_url")

        if email:
            contact_parts.append(f'<a href="mailto:{email}" color="#0284c7">{cls._sanitize(email)}</a>')
        if phone:
            clean_phone = re.sub(r"[^\d+]", "", phone)
            contact_parts.append(f'<a href="tel:{clean_phone}" color="#334155">{cls._sanitize(phone)}</a>')
        if loc:
            contact_parts.append(cls._sanitize(loc))
        if linkedin:
            clean_in = linkedin if linkedin.startswith("http") else f"https://{linkedin}"
            display_in = linkedin.replace("https://www.", "").replace("https://", "").replace("http://", "")
            contact_parts.append(f'<a href="{clean_in}" color="#0284c7">LinkedIn: {cls._sanitize(display_in)}</a>')
        if github:
            clean_gh = github if github.startswith("http") else f"https://{github}"
            display_gh = github.replace("https://www.", "").replace("https://", "").replace("http://", "")
            contact_parts.append(f'<a href="{clean_gh}" color="#0284c7">GitHub: {cls._sanitize(display_gh)}</a>')
        if portfolio:
            clean_port = portfolio if portfolio.startswith("http") else f"https://{portfolio}"
            display_port = portfolio.replace("https://www.", "").replace("https://", "").replace("http://", "")
            contact_parts.append(f'<a href="{clean_port}" color="#0284c7">Portfolio: {cls._sanitize(display_port)}</a>')

        if contact_parts:
            story.append(Paragraph(" &bull; ".join(contact_parts), contacts_style))

        story.append(HRFlowable(width="100%", thickness=1, color=rule_color, spaceAfter=8, spaceBefore=0))

        # 2. Professional Summary
        summary = resume_data.get("summary") or ""
        if summary.strip():
            story.append(Paragraph("Professional Summary", sec_header_style))
            story.append(Paragraph(cls._sanitize(summary), body_style))
            story.append(Spacer(1, 4))

        # 3. Education
        education = resume_data.get("education") or []
        if education:
            story.append(Paragraph("Education", sec_header_style))
            for edu in education:
                degree = edu.get("degree") or "Bachelor of Technology"
                inst = edu.get("institution") or "Lovely Professional University"
                cgpa = edu.get("cgpa") or ""
                year = edu.get("year") or edu.get("graduation_year") or ""

                col1 = f"<b>{cls._sanitize(degree)}</b><br/><font color='#475569'>{cls._sanitize(inst)}</font>"
                col2_parts = []
                if year:
                    col2_parts.append(cls._sanitize(year))
                if cgpa:
                    col2_parts.append(f"<b>CGPA: {cls._sanitize(cgpa)}</b>")
                col2 = "<br/>".join(col2_parts)

                t = Table(
                    [[Paragraph(col1, body_style), Paragraph(col2, ParagraphStyle("Right", parent=body_style, alignment=2))]],
                    colWidths=[130 * mm, 50 * mm]
                )
                t.setStyle(TableStyle([
                    ('VALIGN', (0,0), (-1,-1), 'TOP'),
                    ('TOPPADDING', (0,0), (-1,-1), 1),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                    ('LEFTPADDING', (0,0), (-1,-1), 0),
                    ('RIGHTPADDING', (0,0), (-1,-1), 0),
                ]))
                story.append(t)
            story.append(Spacer(1, 4))

        # 4. Technical Skills
        skills = resume_data.get("skills") or {}
        if skills:
            story.append(Paragraph("Technical Skills", sec_header_style))
            skill_lines = []
            if isinstance(skills, dict):
                for category, val in skills.items():
                    cat_name = category.replace("_", " ").title()
                    if isinstance(val, list):
                        val_str = ", ".join(val)
                    else:
                        val_str = str(val)
                    if val_str.strip():
                        skill_lines.append(f"<b>{cls._sanitize(cat_name)}:</b> {cls._sanitize(val_str)}")
            elif isinstance(skills, list):
                skill_lines.append(f"<b>Skills:</b> {cls._sanitize(', '.join(skills))}")

            for sl in skill_lines:
                story.append(Paragraph(sl, body_style))
            story.append(Spacer(1, 4))

        # 5. Engineering Projects
        projects = resume_data.get("projects") or []
        if projects:
            story.append(Paragraph("Engineering Projects", sec_header_style))
            for proj in projects:
                title = proj.get("name") or proj.get("title") or "Technical Project"
                tech = proj.get("technologies") or proj.get("tech") or ""
                link = proj.get("link") or ""
                bullets = proj.get("bullets") or []
                desc = proj.get("description") or proj.get("desc") or ""

                title_part = f"<b>{cls._sanitize(title)}</b>"
                if tech:
                    title_part += f" <font color='#64748b' size='8'>| {cls._sanitize(tech)}</font>"
                link_part = f'<a href="{link}" color="#0284c7">{cls._sanitize(link)}</a>' if link else ""

                t = Table(
                    [[Paragraph(title_part, bold_item_title), Paragraph(link_part, ParagraphStyle("RightLink", parent=body_style, alignment=2))]],
                    colWidths=[140 * mm, 40 * mm]
                )
                t.setStyle(TableStyle([
                    ('VALIGN', (0,0), (-1,-1), 'TOP'),
                    ('TOPPADDING', (0,0), (-1,-1), 1),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 1),
                    ('LEFTPADDING', (0,0), (-1,-1), 0),
                    ('RIGHTPADDING', (0,0), (-1,-1), 0),
                ]))
                story.append(t)

                if bullets and isinstance(bullets, list):
                    for b in bullets:
                        if str(b).strip():
                            story.append(Paragraph(f"&bull; {cls._sanitize(str(b))}", bullet_style))
                elif desc:
                    for d_line in desc.split("\n"):
                        if d_line.strip():
                            clean_line = d_line.lstrip("•- \t")
                            story.append(Paragraph(f"&bull; {cls._sanitize(clean_line)}", bullet_style))
                story.append(Spacer(1, 4))

        # 6. Experience & Internships
        exp_list = resume_data.get("experience") or resume_data.get("internships") or []
        if exp_list:
            story.append(Paragraph("Experience & Internships", sec_header_style))
            for exp in exp_list:
                role_title = exp.get("role") or exp.get("title") or "Intern"
                company = exp.get("company") or ""
                dur = exp.get("duration") or exp.get("dates") or ""
                loc = exp.get("location") or ""
                bullets = exp.get("bullets") or []
                desc = exp.get("description") or exp.get("desc") or ""

                col1 = f"<b>{cls._sanitize(role_title)}</b> &mdash; {cls._sanitize(company)}"
                col2 = cls._sanitize(f"{dur} {('| ' + loc) if loc else ''}")

                t = Table(
                    [[Paragraph(col1, bold_item_title), Paragraph(col2, ParagraphStyle("RightExp", parent=sub_item_style, alignment=2))]],
                    colWidths=[130 * mm, 50 * mm]
                )
                t.setStyle(TableStyle([
                    ('VALIGN', (0,0), (-1,-1), 'TOP'),
                    ('TOPPADDING', (0,0), (-1,-1), 1),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 1),
                    ('LEFTPADDING', (0,0), (-1,-1), 0),
                    ('RIGHTPADDING', (0,0), (-1,-1), 0),
                ]))
                story.append(t)

                if bullets and isinstance(bullets, list):
                    for b in bullets:
                        if str(b).strip():
                            story.append(Paragraph(f"&bull; {cls._sanitize(str(b))}", bullet_style))
                elif desc:
                    for d_line in desc.split("\n"):
                        if d_line.strip():
                            clean_line = d_line.lstrip("•- \t")
                            story.append(Paragraph(f"&bull; {cls._sanitize(clean_line)}", bullet_style))
                story.append(Spacer(1, 4))

        # 7. Industry Certifications
        certs = resume_data.get("certifications") or []
        if certs:
            story.append(Paragraph("Industry Certifications", sec_header_style))
            for c in certs:
                if str(c).strip():
                    story.append(Paragraph(f"&bull; {cls._sanitize(str(c))}", bullet_style))
            story.append(Spacer(1, 4))

        # 8. Honors & Achievements
        achievements = resume_data.get("achievements") or []
        if achievements:
            story.append(Paragraph("Honors & Achievements", sec_header_style))
            for a in achievements:
                if str(a).strip():
                    story.append(Paragraph(f"&bull; {cls._sanitize(str(a))}", bullet_style))
            story.append(Spacer(1, 4))

        # Build document
        doc.build(story)
        buffer.seek(0)
        return buffer

    @staticmethod
    def _sanitize(text: str) -> str:
        if not text:
            return ""
        # Convert HTML entities and escape for ReportLab XML/HTML parser
        escaped = html.escape(str(text))
        # Support basic bold tags if already formatted
        return escaped

resume_pdf_service = ResumePDFService()
