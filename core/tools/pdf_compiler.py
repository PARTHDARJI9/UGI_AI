import os
import re
from datetime import datetime
from logs.logger import logger
from config.settings import settings

class ReportCompiler:
    """Compiles LaTeX and styled PDF reports for UGI AI."""
    
    REPORTS_DIR = os.path.join(settings.BASE_DIR, "workspace", "reports")
    
    @classmethod
    def compile_report(cls, title: str, content: str, author: str = "UGI AI System", doc_format: str = "pdf") -> str:
        """
        Compiles structured markdown/text into LaTeX (.tex) and printable styled report documents.
        """
        os.makedirs(cls.REPORTS_DIR, exist_ok=True)
        safe_title = re.sub(r'[^a-zA-Z0-9_\- ]', '', title).replace(' ', '_')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        tex_path = os.path.join(cls.REPORTS_DIR, f"{safe_title}_{timestamp}.tex")
        html_path = os.path.join(cls.REPORTS_DIR, f"{safe_title}_{timestamp}.html")
        
        # 1. Generate LaTeX Source File
        tex_content = cls._generate_latex_source(title, content, author)
        with open(tex_path, "w", encoding="utf-8") as f:
            f.write(tex_content)
            
        # 2. Generate Professional Printable Report (HTML/CSS Print-ready)
        html_content = cls._generate_html_report(title, content, author)
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
            
        # 3. Check if pdflatex is available on system PATH
        import subprocess
        pdf_path = os.path.join(cls.REPORTS_DIR, f"{safe_title}_{timestamp}.pdf")
        try:
            res = subprocess.run(["pdflatex", "-version"], capture_output=True, text=True, timeout=3)
            if res.returncode == 0:
                subprocess.run(
                    ["pdflatex", "-output-directory", cls.REPORTS_DIR, tex_path],
                    capture_output=True,
                    timeout=15
                )
                if os.path.exists(pdf_path):
                    logger.info(f"[ReportCompiler] Compiled LaTeX PDF to {pdf_path}")
                    return f"Report successfully compiled to LaTeX & PDF: {pdf_path}"
        except Exception:
            pass
            
        logger.info(f"[ReportCompiler] Saved report documents (LaTeX: {tex_path}, HTML Report: {html_path})")
        return f"Report compiled successfully:\n• LaTeX Source: {tex_path}\n• Printable HTML Report: {html_path}"

    @classmethod
    def _generate_latex_source(cls, title: str, content: str, author: str) -> str:
        # Simple markdown to LaTeX text conversions
        clean_content = content.replace("# ", "\\section{").replace("## ", "\\subsection{")
        # Replace bold and italics
        clean_content = re.sub(r'\*\*(.*?)\*\*', r'\\textbf{\1}', clean_content)
        clean_content = re.sub(r'\*(.*?)\*', r'\\textit{\1}', clean_content)
        clean_content = re.sub(r'`(.*?)`', r'\\texttt{\1}', clean_content)
        
        return f"""\\documentclass[11pt,a4paper]{{article}}
\\usepackage[utf8]{{inputenc}}
\\usepackage{{amsmath}}
\\usepackage{{amsfonts}}
\\usepackage{{amssymb}}
\\usepackage{{graphicx}}
\\usepackage{{hyperref}}
\\usepackage{{geometry}}
\\geometry{{margin=1in}}

\\title{{\\textbf{{{title}}}}}
\\author{{{author}}}
\\date{{\\today}}

\\begin{{document}}
\\maketitle
\\hrule
\\vspace{{1em}}

{clean_content}

\\vspace{{2em}}
\\hrule
\\small
\\textit{{Report compiled autonomously by UGI AI Intelligence Engine.}}
\\end{{document}}
"""

    @classmethod
    def _generate_html_report(cls, title: str, content: str, author: str) -> str:
        # Basic markdown to HTML conversion
        body_html = content
        body_html = re.sub(r'^### (.*)$', r'<h3>\1</h3>', body_html, flags=re.MULTILINE)
        body_html = re.sub(r'^## (.*)$', r'<h2>\1</h2>', body_html, flags=re.MULTILINE)
        body_html = re.sub(r'^# (.*)$', r'<h1>\1</h1>', body_html, flags=re.MULTILINE)
        body_html = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', body_html)
        body_html = re.sub(r'\*(.*?)\*', r'<em>\1</em>', body_html)
        body_html = re.sub(r'`(.*?)`', r'<code>\1</code>', body_html)
        body_html = body_html.replace('\n\n', '</p><p>').replace('\n', '<br>')
        
        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{title}</title>
    <style>
        @media print {{
            body {{ background: white; color: black; padding: 0; }}
            .report-card {{ box-shadow: none; border: none; }}
        }}
        body {{
            font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
            background: #f8fafc;
            color: #1e293b;
            padding: 40px 20px;
            line-height: 1.6;
        }}
        .report-card {{
            max-width: 850px;
            margin: 0 auto;
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 50px 60px;
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);
        }}
        .header {{ border-bottom: 2px solid #3b82f6; padding-bottom: 20px; margin-bottom: 30px; }}
        h1 {{ font-size: 32px; color: #0f172a; margin: 0 0 10px 0; }}
        .meta {{ color: #64748b; font-size: 14px; display: flex; justify-content: space-between; }}
        h2 {{ color: #1e40af; border-bottom: 1px solid #e2e8f0; padding-bottom: 8px; margin-top: 30px; }}
        h3 {{ color: #2563eb; }}
        code {{ background: #f1f5f9; padding: 2px 6px; border-radius: 4px; font-family: monospace; font-size: 0.9em; }}
        .footer {{ margin-top: 50px; padding-top: 20px; border-top: 1px solid #e2e8f0; font-size: 12px; color: #94a3b8; text-align: center; }}
    </style>
</head>
<body>
    <div class="report-card">
        <div class="header">
            <h1>{title}</h1>
            <div class="meta">
                <span><strong>Author:</strong> {author}</span>
                <span><strong>Date:</strong> {datetime.now().strftime('%B %d, %Y')}</span>
            </div>
        </div>
        <div class="content">
            <p>{body_html}</p>
        </div>
        <div class="footer">
            Generated by UGI AI Orchestration Engine • System Verification Complete
        </div>
    </div>
</body>
</html>"""

# Register in ToolManager
from core.tool_manager.manager import tool_manager
from core.tool_manager.permission_system import RiskLevel

def compile_pdf_report_tool(title: str, report_content: str) -> str:
    """Compiles a report into LaTeX and styled printable document."""
    return ReportCompiler.compile_report(title, report_content)

tool_manager.register_tool(
    name="compile_pdf_report",
    func=compile_pdf_report_tool,
    description="Compiles structured text into LaTeX (.tex) and printable PDF/HTML reports.",
    risk_level=RiskLevel.LOW
)
