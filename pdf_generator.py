from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, Frame, PageTemplate
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, white
import os
from datetime import datetime
import matplotlib.pyplot as plt
import tempfile
from reportlab.platypus import NextPageTemplate
from reportlab.lib.utils import ImageReader



class PDFGenerator:
    def __init__(self, logo_path: str = None, cover_path: str = None, introduction_path: str = None, Kya_naam_du_path: str = None, Kya_naam_du_path_1: str = None):
        self.styles = getSampleStyleSheet()
        self.logo_path = logo_path
        self.cover_path = cover_path
        self.setup_custom_styles()
        self.introduction_path = introduction_path
        self.Kya_naam_du_path = Kya_naam_du_path
        self.Kya_naam_du_path_1 = Kya_naam_du_path_1
        print("✅ [INIT] PDFGenerator initialized with given image paths.")

    def setup_custom_styles(self):
        self.styles.add(ParagraphStyle(
            name='ReportTitle',
            parent=self.styles['Title'],
            fontSize=24,
            textColor=HexColor('#2C3E50'),
            spaceAfter=16,
            alignment=1,
        ))
        self.styles.add(ParagraphStyle(
            name='ReportHeader',
            fontSize=14,
            textColor=white,
            backColor=HexColor('#066819'),
            leading=18,
            spaceBefore=12,
            spaceAfter=8,
            alignment=0,
            borderPadding=(6, 6, 6, 6),
        ))
        self.styles.add(ParagraphStyle(
            name='ReportBodyText',
            fontSize=11,
            leading=14,
            spaceAfter=6,
            leftIndent=12,
            rightIndent=12,
        ))
        print("✅ [STYLE] Custom styles set up.")

    def get_scaled_image(self, image_path, max_width, max_height):
        try:
            img_reader = ImageReader(image_path)
            img_width, img_height = img_reader.getSize()

            width_ratio = max_width / img_width
            height_ratio = max_height / img_height
            scale = min(width_ratio, height_ratio)

            scaled_width = img_width * scale
            scaled_height = img_height * scale

            print(f"✅ Scaling image {image_path} to fit {max_width}x{max_height} — scaled size: {scaled_width}x{scaled_height}")

            return Image(image_path, width=scaled_width, height=scaled_height)
        except Exception as e:
            print(f"❌ Failed to scale image {image_path}: {e}")
            return None

    def _draw_background(self, canvas, doc):
        canvas.saveState()
        canvas.setFillColor(HexColor('#F4F6F7'))
        canvas.rect(0, 0, doc.pagesize[0], doc.pagesize[1], stroke=0, fill=1)
        canvas.restoreState()

    def generate_career_report(
        self,
        session_id: str,
        predicted_careers: list,
        work_on: str,
        roadmap: str,
        conclusion: str,
        qa_pairs: list,
        user_details: dict,
        keyword_scores: dict
    ) -> str:

        print("✅ [1] Starting report generation")
        os.makedirs("generated_pdfs", exist_ok=True)
        print("✅ [2] Ensured 'generated_pdfs' directory exists")

        filename = f"career_report_{session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join("generated_pdfs", filename)
        print(f"✅ [3] Filepath generated: {filepath}")

        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            topMargin=0.8 * inch,
            bottomMargin=0.5 * inch,
            leftMargin=0.7 * inch,
            rightMargin=0.7 * inch
        )
        print("✅ [4] SimpleDocTemplate initialized")

        cover_frame = Frame(0, 0, A4[0], A4[1], leftPadding=0, bottomPadding=0, rightPadding=0, topPadding=0)
        normal_frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)
        doc.addPageTemplates([
            PageTemplate(id='Cover', frames=[cover_frame]),
            PageTemplate(id='Normal', frames=[normal_frame], onPage=self._draw_background)
        ])
        print("✅ [5] Page templates set")

        story = []

        # Cover image
        if self.cover_path and os.path.exists(self.cover_path):
            print(f"✅ [6] Cover image found at {self.cover_path}")
            story.append(Image(self.cover_path, width=doc.width, height=doc.height))
            story.append(PageBreak())
        else:
            print(f"❌ [6] Cover image NOT found at {self.cover_path}")

        if self.introduction_path and os.path.exists(self.introduction_path):
            print(f"✅ [7] Introduction image found at {self.introduction_path}")
            story.append(NextPageTemplate('Cover'))
            story.append(Image(self.introduction_path, width=doc.width, height=doc.height))
            story.append(PageBreak())
            story.append(NextPageTemplate('Normal'))  


        # Logo
        if self.logo_path and os.path.exists(self.logo_path):
            print(f"✅ [8] Logo found at {self.logo_path}")
            story.append(Image(self.logo_path, width=1.5 * inch, height=1.5 * inch))
            story.append(Spacer(1, 8))
        else:
            print(f"❌ [8] Logo NOT found at {self.logo_path}")

        print("✅ [9] Adding report title")
        story.append(Paragraph("Career Guidance Report", self.styles['ReportTitle']))

        print("✅ [10] Adding top careers")
        story.append(Paragraph("1. Top Predicted Career Options", self.styles['ReportHeader']))
        for i, career in enumerate(predicted_careers[:3], start=1):
            story.append(Paragraph(f"{i}. {career}", self.styles['ReportBodyText']))
        story.append(Spacer(1, 12))

        print("✅ [11] Adding work-on section")
        story.append(Paragraph("2. What Should You Work On", self.styles['ReportHeader']))
        work_lines = work_on.split('\n')
        story.append(Paragraph(work_lines[0], self.styles['ReportBodyText']))
        for idx, bullet in enumerate(work_lines[1:], start=1):
            story.append(Paragraph(f"{idx}. {bullet.strip()}", self.styles['ReportBodyText']))
            story.append(Spacer(1, 4))
        story.append(Spacer(1, 12))

        print("✅ [12] Adding roadmap")
        story.append(Paragraph("3. Roadmap for You", self.styles['ReportHeader']))
        roadmap_lines = roadmap.split('\n')
        story.append(Paragraph(roadmap_lines[0], self.styles['ReportBodyText']))
        for idx, step in enumerate(roadmap_lines[1:], start=1):
            story.append(Paragraph(f"{idx}. {step.strip()}", self.styles['ReportBodyText']))
            story.append(Spacer(1, 4))
        story.append(Spacer(1, 12))

        print("✅ [13] Adding conclusion")
        story.append(Paragraph("4. Conclusion", self.styles['ReportHeader']))
        story.append(Paragraph(conclusion, self.styles['ReportBodyText']))
        story.append(PageBreak())

        # Keyword Scores Graph
        if keyword_scores:
            print("✅ [14] Plotting keyword scores")
            keywords = list(keyword_scores.keys())
            scores = list(keyword_scores.values())

            plt.figure(figsize=(6, 3))
            plt.bar(keywords, scores, color="#066819")
            plt.xlabel("Keywords")
            plt.ylabel("Score")
            plt.title("Keyword Scores")
            plt.xticks(rotation=45, ha="right")
            plt.tight_layout()

            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmpfile:
                    graph_path = tmpfile.name
                    plt.savefig(graph_path, dpi=150)
                    plt.close()
                    print(f"✅ [15] Graph saved at: {graph_path}")
                    story.append(Paragraph("Keyword Performance", self.styles['ReportHeader']))
                    story.append(Image(graph_path, width=6 * inch, height=3 * inch))
                    story.append(Spacer(1, 12))
            except Exception as e:
                print(f"❌ [15] Failed to create graph image: {e}")
        else:
            print("⚠️ [14] No keyword_scores provided.")

        story.append(PageBreak())

        print("✅ [16] Adding interview responses")
        story.append(Paragraph("Interview Responses", self.styles['ReportHeader']))
        for idx, qa in enumerate(qa_pairs, start=1):
            story.append(Paragraph(f"Question {idx}: {qa['question']}", self.styles['ReportBodyText']))
            story.append(Paragraph(f"Answer {idx}: {qa['answer']}", self.styles['ReportBodyText']))
            story.append(Spacer(1, 6))

        if self.Kya_naam_du_path and os.path.exists(self.Kya_naam_du_path):
            scaled_img = self.get_scaled_image(self.Kya_naam_du_path, 494.48, 748.29)
            if scaled_img:
                story.append(scaled_img)
                story.append(PageBreak())
        else:
            print("❌ Kya_naam_du_path_1 not found")

        if self.Kya_naam_du_path_1 and os.path.exists(self.Kya_naam_du_path_1):
            scaled_img = self.get_scaled_image(self.Kya_naam_du_path_1, 494.48, 748.29)
            if scaled_img:
                story.append(scaled_img)
                story.append(PageBreak())
        else:
            print("❌ Kya_naam_du_path_1 not found")

        try:
            print("🛠️ [19] Building PDF document...")
            doc.build(story)
            print(f"✅ [20] PDF successfully created at: {filepath}")
        except Exception as e:
            print(f"❌ [19] PDF generation failed: {e}")
            raise e

        return filepath
