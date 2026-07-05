"""PDF incident report generation (ReportLab)."""

from __future__ import annotations

import io
import logging
from datetime import datetime
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)

LEVEL_COLORS = {"LOW": "#32D74B", "MEDIUM": "#FFD60A", "HIGH": "#FF9500", "CRITICAL": "#FF3B30"}


def build_incident_pdf(incident: dict, timeline: list[dict]) -> bytes:
    """Render an incident dict (+ timeline event dicts) into a PDF byte string."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        Image,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1x", parent=styles["Heading1"], textColor=colors.HexColor("#111111"))
    h2 = ParagraphStyle("h2x", parent=styles["Heading2"], textColor=colors.HexColor("#333333"), spaceBefore=14)
    body = styles["BodyText"]
    level = incident.get("threat_level", "LOW")

    story = [
        Paragraph("AwareX — Incident Report", h1),
        Paragraph(
            f"Incident #{incident['id']} &nbsp;|&nbsp; Generated {datetime.now():%Y-%m-%d %H:%M} "
            f"&nbsp;|&nbsp; Camera: {incident.get('camera_name') or incident.get('camera_id', 'n/a')}",
            body,
        ),
        Spacer(1, 8),
        Table(
            [[Paragraph(f"<b>THREAT LEVEL: {level}</b> — Threat Index {incident.get('threat_score', 0):.1f}/100", body)]],
            colWidths=[17 * cm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(LEVEL_COLORS.get(level, "#cccccc"))),
                ("BOX", (0, 0), (-1, -1), 1, colors.black),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]),
        ),
        Paragraph("Incident Summary", h2),
        Paragraph(incident.get("summary") or "—", body),
        Paragraph("Scene Context", h2),
        Paragraph(incident.get("scene_context") or "—", body),
    ]

    # Snapshot evidence
    snapshot_path = incident.get("snapshot_path")
    if snapshot_path:
        full = Path(settings.MEDIA_DIR) / snapshot_path
        if full.exists():
            story += [Paragraph("Evidence Snapshot (privacy-filtered)", h2),
                      Image(str(full), width=14 * cm, height=10.5 * cm, kind="proportional")]

    # Threat breakdown table
    breakdown = incident.get("threat_breakdown") or []
    if breakdown:
        story.append(Paragraph("Threat Analysis (explainable contributions)", h2))
        rows = [["Event", "Weight", "Decay", "Contribution"]]
        for c in breakdown[:12]:
            rows.append([c.get("event_type", ""), str(c.get("base_weight", "")),
                         f"×{c.get('decay_factor', '')}", f"+{c.get('contribution', '')}"])
        story.append(Table(rows, colWidths=[7 * cm, 3 * cm, 3 * cm, 4 * cm], style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#222222")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ])))

    # Agent reasoning
    story += [
        Paragraph("Agent Reasoning", h2), Paragraph((incident.get("reasoning") or "—").replace("\n", "<br/>"), body),
        Paragraph("Prediction", h2), Paragraph(incident.get("prediction") or "—", body),
        Paragraph("Recommended Actions", h2), Paragraph((incident.get("recommendation") or "—").replace("\n", "<br/>"), body),
    ]

    # Detected objects
    detections = incident.get("detections") or []
    if detections:
        story.append(Paragraph("Detected Objects", h2))
        rows = [["Class", "Confidence", "Track ID"]]
        for d in detections[:20]:
            rows.append([d.get("class", ""), f"{d.get('confidence', 0):.2f}", str(d.get("track_id") or "—")])
        story.append(Table(rows, colWidths=[8 * cm, 4 * cm, 4 * cm], style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#222222")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ])))

    # Timeline
    if timeline:
        story.append(Paragraph("Event Timeline", h2))
        rows = [["Time", "Event", "Description"]]
        for e in timeline[:25]:
            ts = e.get("created_at")
            ts_str = ts.strftime("%H:%M:%S") if isinstance(ts, datetime) else str(ts)[:19]
            rows.append([ts_str, e.get("event_type", ""), Paragraph(e.get("description", ""), ParagraphStyle("cell", fontSize=8))])
        story.append(Table(rows, colWidths=[3 * cm, 4 * cm, 10 * cm], style=TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#222222")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ])))

    # SOPs referenced
    sops = incident.get("sop_references") or []
    if sops:
        story.append(Paragraph("Standard Operating Procedures Referenced", h2))
        for s in sops:
            name = s.get("name") if isinstance(s, dict) else str(s)
            story.append(Paragraph(f"• {name}", body))

    story += [Spacer(1, 16),
              Paragraph("<i>Generated automatically by the AwareX Report Generation Agent. "
                        "Faces are blurred at capture time for privacy compliance.</i>", body)]

    doc.build(story)
    return buffer.getvalue()
