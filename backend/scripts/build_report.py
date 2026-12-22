import shutil
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from matplotlib import get_data_path
from reportlab.pdfbase.pdfmetrics import registerFont, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.platypus.tableofcontents import TableOfContents

from app.ai.tool_registry import REGISTRY
from app.config import ROOT
from app.database import Session
from app.machine_learning.prediction import latest_model

PROJECT = ROOT.parent
OUT = PROJECT / "reports"
PDF_DIR = PROJECT / "output" / "pdf"
GREEN = colors.HexColor("#064e3b")
HEADINGS = [
    ("Introduction", "Sam's AI is a local MVP for a supermarket and cafe. A manager can review historical sales, assess product movement and request a revenue forecast from the same application."),
    ("Project Background", "The AIGW201 brief asks for an English-speaking manager assistant that can analyze a dataset and perform classification or prediction [1]."),
    ("Objectives", "Build a conversational assistant grounded in retail services, an independently trained data pipeline, and native function calling."),
    ("Requirements Analysis", "The official brief requires one ML model and one data pipeline. This implementation evaluates both sales regression and product classification."),
    ("System Architecture", "React and Axios call FastAPI. Pydantic validates inputs, JWT and roles protect routes, SQLAlchemy manages SQLite, and background jobs publish evaluated model versions."),
    ("Technology Selection", "FastAPI exposes Python services in one process. Scikit-learn provides comparable estimators and pipeline persistence. Gemini handles conversation and function choice."),
    ("Dataset Description", "The seed-42 simulator creates exactly 730 local calendar days of retail sales, 100 products and 10 categories. Prices, discounts, calendar demand and stock movements vary. The data is synthetic."),
    ("Data Preprocessing", "Validation checks UTF-8, headers, unique line IDs and accounting arithmetic. Invalid, incomplete and duplicate records are counted and removed. The original snapshot is fingerprinted."),
    ("Data Pipeline", "Clean sales lines are aggregated into daily net revenue. Missing calendar days are filled with zero. Each revenue row uses calendar fields, 1-, 7- and 14-day lags and rolling means from days before the target. The earlier 80% of eligible days trains the evaluation model. The later 20% is the holdout. TimeSeriesSplit is used within the training period [3]."),
    ("AI Chatbot Implementation", "The API loads recent SQLite messages and requests a Markdown answer in English or Vietnamese. It passes up to 12 recent messages within a 12,000-character history budget. The interface renders charts and tables from structured Python results. The backend retries HTTP 503 at most once per chat request."),
    ("Machine Learning Implementation", "Random Forest regression averages predictions from multiple decision trees [2]. The revenue baseline uses observed revenue from seven days earlier. For a multi-day forecast, each predicted value is appended to history before computing the next day's lag features. Product movement uses historical 30-day features and next-30-day sales targets. Training-target quantiles define the three movement classes for both splits."),
    ("Function Calling Implementation", "The backend sends named tool declarations to Gemini. Gemini returns a native FunctionCall with arguments [4]. The backend checks the name against its registry, validates arguments with Pydantic and calls a read-only Python service. It attaches the matching call ID to the FunctionResponse and requests the final answer. Up to 20 preview rows per tool result are sent for explanation, with full-period totals where available. Local charts use the complete time series."),
    ("Model Evaluation", "MAE is the average absolute error in VND. MSE averages squared errors in VND squared and RMSE converts the result back to VND. R-squared measures fit relative to using the mean. The one-step holdout uses previously observed revenue. The separate recursive holdout uses prior predictions after the first day. Classification precision, recall and F1 are averaged equally over the three classes."),
    ("System Testing", "The Python suite passed 11 tests covering data generation, validation, training, inference, a simulated SDK round trip and bounded retries."),
    ("Results and Discussion", "The one-step revenue model is compared with the same-day-last-week baseline. The recursive experiment covers a different horizon, so its errors should be read independently. For movement classification, macro F1 gives equal weight to each class while accuracy counts correct predictions across all products."),
    ("Limitations", "Synthetic results do not measure real-store accuracy. Holiday features cover selected fixed calendar dates. Stock turnover approximates stock using stock observed at transaction time."),
    ("Future Improvements", "Evaluate real, permitted data with multiple rolling origins and horizon-specific errors. Calibrate movement probabilities and compare seasonality assumptions."),
    ("Conclusion", "Sam's AI implements the chatbot, machine learning pipeline and function calling requested by the brief. The trained models and local tests provide reproducible evidence on the synthetic dataset. The controlled test and localhost demonstration recorded two native business tool calls and answers based on synthetic data. Selection accuracy across the full registry remains unmeasured."),
]
REFERENCES = [
    ("[1] AIGW201 Introduction to AI. Coursework brief. Module handout supplied for this project.", None),
    ("[2] Scikit-learn developers. RandomForestRegressor. Scikit-learn documentation.", "https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html"),
    ("[3] Scikit-learn developers. TimeSeriesSplit. Scikit-learn documentation.", "https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html"),
    ("[4] Google. Function calling with the Gemini API. Google AI for Developers.", "https://aistudio.google.com/docs/function-calling"),
]

def sources():
    files = sorted((ROOT / "app").rglob("*.py")) + sorted((ROOT / "migrations").rglob("*.py"))
    return files + [ROOT / "scripts" / "bootstrap.py"]

def report_table(rows, widths):
    table = Table(rows, colWidths=[width * mm for width in widths], repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
    ]))
    return table


def metric_grid(metrics, baseline, keys):
    rows = [["Metric", "Random Forest", baseline]]
    for key in keys:
        formatter = ",.3f" if key != "mse" else ",.1f"
        rows.append([key.upper(), format(metrics["test"][key], formatter),
                     format(metrics["baseline"][key], formatter)])
    return report_table(rows, [39, 61, 70])


def architecture():
    diagram = Drawing(470, 145)
    def box(x, y, width, label):
        diagram.add(Rect(x, y, width, 28, rx=5, ry=5, fillColor=colors.HexColor("#edf7f2"), strokeColor=GREEN))
        diagram.add(String(x + width / 2, y + 10, label, fontSize=9, textAnchor="middle", fillColor=GREEN))

    def arrow(x1, y1, x2, y2):
        from math import atan2, cos, sin
        angle = atan2(y2 - y1, x2 - x1)
        diagram.add(Line(x1, y1, x2, y2, strokeColor=GREEN))
        diagram.add(Polygon([x2, y2, x2 - 7*cos(angle - .4), y2 - 7*sin(angle - .4),
                             x2 - 7*cos(angle + .4), y2 - 7*sin(angle + .4)],
                            fillColor=GREEN, strokeColor=None))

    box(3, 106, 128, "React browser UI")
    box(170, 106, 131, "FastAPI backend")
    box(339, 106, 128, "Gemini API")
    box(170, 57, 131, "Validated Python tools")
    box(3, 8, 128, "SQLite sales data")
    box(170, 8, 131, "CSV pipeline")
    box(339, 8, 128, "Joblib models")
    arrow(131, 120, 170, 120)
    arrow(301, 122, 339, 122)
    arrow(339, 113, 301, 113)
    arrow(235, 106, 235, 85)
    arrow(170, 62, 106, 36)
    arrow(301, 62, 365, 36)
    arrow(301, 22, 339, 22)
    return diagram


class CourseworkDocument(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        key = getattr(flowable, "contents_key", None)
        if key is None:
            return
        self.canv.bookmarkPage(key)
        self.notify("TOCEntry", (0, flowable.getPlainText(), self.page, key))


def contents_heading(title, style, key):
    paragraph = Paragraph(title, style)
    paragraph.contents_key = key
    return paragraph


def footer(canvas, doc):
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GREEN)
    canvas.drawString(16 * mm, 11 * mm, "AIGW201  |  Sam's AI  |  Coursework report")
    canvas.drawRightString(194 * mm, 11 * mm, str(doc.page))

def main():
    OUT.mkdir(exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    with Session() as db:
        entries = {kind: latest_model(db, kind) for kind in ("regression", "classification")}
    for kind, entry in entries.items():
        folder = Path(entry.file_path)
        target = OUT / kind
        target.mkdir(exist_ok=True)
        for artifact in folder.iterdir():
            if artifact.suffix in {".json", ".csv", ".png"}:
                shutil.copyfile(artifact, target / artifact.name)
    reg, clf = (entries[kind].metrics for kind in ("regression", "classification"))
    style = getSampleStyleSheet()
    style["Title"].textColor = GREEN
    registerFont(TTFont("ReportMono", str(Path(get_data_path()) / "fonts/ttf/DejaVuSansMono.ttf")))
    contents = TableOfContents()
    contents.levelStyles = [ParagraphStyle("ContentsEntry", fontName="Helvetica", fontSize=10,
                                            leading=16, leftIndent=0, rightIndent=18)]
    contents.dotsMinLevel = 0
    story = [Paragraph("Sam's AI", style["Title"]),
             Paragraph("Intelligent Retail Management System", style["Heading2"]),
             Paragraph("AIGW201 Introduction to AI | Coursework report", style["Normal"]),
             Paragraph("Module: AIGW201 Introduction to AI", style["BodyText"]),
             Paragraph("Student name  Le Nguyen Nhu Quynh", style["BodyText"]),
             Paragraph("Student ID  001512844", style["BodyText"]),
             Spacer(1, 5 * mm), Paragraph("Table of Contents", style["Heading1"]), contents, PageBreak()]
    for index, (name, body) in enumerate(HEADINGS, 1):
        story += [contents_heading(f"{index}. {name}", style["Heading2"], f"section-{index}"),
                  Paragraph(body, style["BodyText"])]
        if name == "System Testing":
            story.extend([
                Paragraph("Controlled live API test", style["Heading3"]),
                Paragraph(
                    "The application returned HTTP 200 for three requests using the live Gemini API. "
                    "The requests covered an English greeting, a revenue query and a forecast. "
                    "Each business prompt exposed one tool with fixed arguments. "
                    "This test verifies the call-and-response cycle under those conditions.", style["BodyText"]),
                Paragraph("Local demonstration", style["Heading3"]),
                Paragraph(
                    "A separate demonstration was conducted on localhost (Figures 5 to 8). "
                    "The interface displayed get_total_revenue for the revenue query and predict_future_sales "
                    "for the forecast. Selection accuracy across all registered tools remains unmeasured.",
                    style["BodyText"]),
            ])
        if name == "System Architecture":
            story += [architecture(), Paragraph(
                "Figure A. Browser requests go to FastAPI. Gemini selects tools, and Python reads SQLite or loads a trained model. The CSV pipeline produces the saved model artifacts.",
                style["BodyText"])]
        if name == "Data Pipeline":
            from sklearn.model_selection import TimeSeriesSplit
            folds = TimeSeriesSplit(n_splits=len(reg["cv_mae"])).split(range(reg["train_samples"]))
            rows = [["Fold", "Training days", "Validation days", "MAE (VND)"]]
            for index, ((train, validation), mae) in enumerate(zip(folds, reg["cv_mae"]), 1):
                rows.append([str(index), str(len(train)), str(len(validation)), f"{mae:,.0f}"])
            story += [Paragraph("TimeSeriesSplit validation results", style["Heading3"]),
                      report_table(rows, [27, 42, 45, 56]),
                      Paragraph("The first fold used the shortest training history and had the largest error. Less training data could contribute, although the folds also cover different dates and may differ in demand variability.",
                                style["BodyText"])]
        if name == "Function Calling Implementation":
            rows = [["Registered tool", "Purpose"]]
            rows.extend((tool_name, Paragraph(escape(tool.description), style["BodyText"]))
                        for tool_name, tool in REGISTRY.items())
            story += [Paragraph("Registered Gemini tools", style["Heading3"]), report_table(rows, [72, 98])]
        if name == "Dataset Description":
            ds = reg["dataset"]
            story.append(Paragraph(f"{ds['valid_rows']:,} valid sale lines from {ds['first_date']} to {ds['last_date']}. "
                                   f"Recorded synthetic revenue: {ds['total_revenue']:,} VND.", style["BodyText"]))
        if name == "Model Evaluation":
            story += [Paragraph("One-step revenue forecast", style["Heading3"]),
                      metric_grid(reg, "Lag-7 baseline", ("mae", "mse", "rmse", "r2")),
                      Paragraph("Product movement classification", style["Heading3"]),
                      metric_grid(clf, "Decision Tree", ("accuracy", "precision", "recall", "f1")),
                      Spacer(1, 3 * mm), Paragraph(
                f"Revenue train/test samples: {reg['train_samples']} / {reg['test_samples']}. Movement train/test samples: "
                f"{clf['train_samples']} / {clf['test_samples']}. Recursive 30-day holdout: "
                f"MAE {reg['recursive_holdout']['mae']:,.0f} VND, RMSE {reg['recursive_holdout']['rmse']:,.0f} VND, "
                f"R-squared {reg['recursive_holdout']['r2']:.3f}.", style["BodyText"])]
        if name == "Results and Discussion":
            improvement = 100 * (1 - reg["test"]["mae"] / reg["baseline"]["mae"])
            story.append(Paragraph(
                f"One-step MAE fell by {improvement:.1f}% against the weekly baseline. "
                f"For movement, the forest achieved macro F1 {clf['test']['f1']:.3f} against "
                f"{clf['baseline']['f1']:.3f} for the decision tree. Their respective accuracies were "
                f"{clf['test']['accuracy']:.1%} and {clf['baseline']['accuracy']:.1%}. "
                "The two criteria therefore give different rankings.", style["BodyText"]))
            matrix = clf["test"]["confusion_matrix"]
            labels = clf["test"]["labels"]
            rows = [["Actual class", "Correct", "Total", "Recall"]]
            for index, label in enumerate(labels):
                correct, total = matrix[index][index], sum(matrix[index])
                rows.append([label, str(correct), str(total), f"{correct / total:.1%}" if total else "Unavailable"])
            story += [Paragraph("Recall by actual product class", style["Heading3"]),
                      report_table(rows, [65, 32, 32, 41]),
                      Paragraph(f"Medium Moving is the weakest class. Of its {sum(matrix[1])} cases, "
                                f"{matrix[1][0]} were predicted as Slow Moving and {matrix[1][2]} as Fast Moving. "
                                "The demand thresholds may split products with similar sales volumes. "
                                "Checking sales counts around the thresholds would be needed to test that explanation.",
                                style["BodyText"])]
    images = [
        ("regression", "actual_vs_predicted.png",
         "The two lines compare actual and predicted daily revenue on the chronological holdout. The model follows some fluctuations, but its predictions often miss or soften the sharpest peaks and troughs."),
        ("regression", "sales_forecast.png",
         "The line shows the 30-day recursive forecast generated from the observed history. Each forecast becomes part of the input to the following day, so errors can accumulate across the horizon."),
        ("classification", "confusion_matrix.png",
         "Rows show actual classes and columns show predicted classes. The diagonal shows correct predictions, while the middle row shows that Medium Moving is frequently assigned to either neighbouring class."),
        ("classification", "feature_importance.png",
         "The bars show how much each feature contributed to reducing impurity in the fitted product classifier. Larger bars indicate more influence within this model. Correlated inputs can share importance."),
    ]
    for index, (kind, filename, caption) in enumerate(images, 1):
        story.append(KeepTogether([
            Paragraph(f"Figure {index}. " + filename.replace("_", " ").removesuffix(".png").capitalize(), style["Heading2"]),
            Image(str(OUT / kind / filename), width=162 * mm, height=87 * mm, kind="proportional"),
            Paragraph(caption, style["BodyText"]),
        ]))
    evidence = [
        ("English conversation", "In response to a question about how the assistant can support a shop manager, Sam's AI described its sales, inventory and forecasting capabilities in English."),
        ("Historical revenue from synthetic transactions", "The query requested net revenue from 1 to 7 December 2026. The get_total_revenue badge identifies the function that returned 22,239,700 VND."),
        ("Seven-day revenue forecast, response", "The response reports 18,926,008 VND for 8 to 14 December 2026 and lists the seven daily estimates. This forecast starts after the last date in the trained model's dataset."),
        ("Seven-day revenue forecast, tool and chart", "This continuation shows the predict_future_sales badge and the chart rendered by the application. The series peaks around 12 to 13 December and falls on 14 December."),
    ]
    for index, (title, caption) in enumerate(evidence, 1):
        screenshot = OUT / "chatbot" / f"student-chat-{index}.png"
        story.append(KeepTogether([
            Paragraph(f"Figure {index + 4}. {title}", style["Heading2"]),
            Image(str(screenshot), width=174 * mm, height=120 * mm, kind="proportional"),
            Paragraph(caption, style["BodyText"]),
        ]))
    references = [contents_heading("References", style["Heading2"], "references")]
    for description, url in REFERENCES:
        link = f' <link href="{escape(url)}" color="#064e3b">Online reference</link> (accessed 14 December 2026).' if url else ""
        references.append(Paragraph(escape(description) + link, style["BodyText"]))
    story.append(KeepTogether(references))
    story.append(PageBreak())
    story.append(contents_heading("Appendix - Python Source Code", style["Heading1"], "appendix"))
    story.append(Paragraph("Selectable source from the current application, migrations and seed script.", style["BodyText"]))
    for file in sources():
        story.append(Paragraph(escape(file.relative_to(ROOT).as_posix()), style["Heading3"]))
        source = file.read_text(encoding="utf-8-sig").expandtabs(4)
        lines = source.splitlines()
        longest = max((stringWidth(line, "ReportMono", 1) for line in lines), default=1) or 1
        code = ParagraphStyle("Code", fontName="ReportMono", fontSize=min(6.5, 485 / longest), leading=8.6)
        for offset in range(0, len(lines), 12):
            story.append(Preformatted("\n".join(lines[offset:offset + 12]), code))
        story.append(Spacer(1, 3 * mm))
    output = PDF_DIR / "AIGW201_Sams_AI_Coursework.pdf"
    CourseworkDocument(str(output), pagesize=(210 * mm, 297 * mm), leftMargin=16 * mm, rightMargin=16 * mm,
                      topMargin=15 * mm, bottomMargin=17 * mm,
                      title="AIGW201 Sam's AI Coursework Report").multiBuild(story, onFirstPage=footer, onLaterPages=footer)
    size = output.stat().st_size
    if size >= 5_000_000:
        raise RuntimeError(f"Report exceeds the coursework limit: {size} bytes")
    print(f"{output.name}: {size:,} bytes; report figures and evaluation files saved.")

if __name__ == "__main__":
    main()
