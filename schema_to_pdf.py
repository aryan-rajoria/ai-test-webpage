import json
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether,
)
from reportlab.platypus.flowables import Flowable
from reportlab.lib.enums import TA_LEFT, TA_CENTER

SCHEMA_PATH = "/home/user/ai-test-webpage/bom-1.7.schema.json"
OUTPUT_PATH = "/home/user/ai-test-webpage/bom-1.7.schema.pdf"

C_PRIMARY   = colors.HexColor("#1E4678")
C_SECONDARY = colors.HexColor("#3C78C8")
C_ACCENT    = colors.HexColor("#DCE6F5")
C_MUTED     = colors.HexColor("#646464")
C_CODE_BG   = colors.HexColor("#F5F5F5")
C_WHITE     = colors.white
C_TEXT      = colors.HexColor("#1E1E1E")
C_REQ       = colors.HexColor("#C0392B")
C_TYPE_BG   = colors.HexColor("#3C78C8")


def make_styles():
    base = getSampleStyleSheet()
    styles = {}

    styles["cover_title"] = ParagraphStyle(
        "cover_title", fontSize=26, fontName="Helvetica-Bold",
        textColor=C_WHITE, alignment=TA_CENTER, spaceAfter=6,
    )
    styles["cover_sub"] = ParagraphStyle(
        "cover_sub", fontSize=14, fontName="Helvetica-Bold",
        textColor=C_WHITE, alignment=TA_CENTER, spaceAfter=4,
    )
    styles["cover_label"] = ParagraphStyle(
        "cover_label", fontSize=10, fontName="Helvetica",
        textColor=C_WHITE, alignment=TA_CENTER, spaceAfter=3,
    )
    styles["section1"] = ParagraphStyle(
        "section1", fontSize=13, fontName="Helvetica-Bold",
        textColor=C_WHITE, backColor=C_PRIMARY,
        spaceBefore=10, spaceAfter=4,
        leftIndent=-4, rightIndent=-4,
        borderPadding=(4, 6, 4, 6),
    )
    styles["section2"] = ParagraphStyle(
        "section2", fontSize=10, fontName="Helvetica-Bold",
        textColor=C_WHITE, backColor=C_SECONDARY,
        spaceBefore=6, spaceAfter=2,
        borderPadding=(3, 5, 3, 5),
    )
    styles["section3"] = ParagraphStyle(
        "section3", fontSize=9, fontName="Helvetica-Bold",
        textColor=C_SECONDARY, spaceBefore=4, spaceAfter=2,
    )
    styles["prop_name"] = ParagraphStyle(
        "prop_name", fontSize=9, fontName="Helvetica-Bold",
        textColor=C_PRIMARY, backColor=C_ACCENT,
        spaceBefore=4, spaceAfter=1,
        borderPadding=(3, 5, 3, 5),
    )
    styles["description"] = ParagraphStyle(
        "description", fontSize=8, fontName="Helvetica-Oblique",
        textColor=C_MUTED, backColor=C_ACCENT,
        spaceAfter=2, leftIndent=4,
        borderPadding=(2, 4, 2, 4),
    )
    styles["kv_key"] = ParagraphStyle(
        "kv_key", fontSize=8, fontName="Helvetica-Bold",
        textColor=C_PRIMARY, spaceAfter=1, leftIndent=8,
    )
    styles["kv_val"] = ParagraphStyle(
        "kv_val", fontSize=8, fontName="Helvetica",
        textColor=C_TEXT, spaceAfter=1, leftIndent=24,
    )
    styles["code"] = ParagraphStyle(
        "code", fontSize=7, fontName="Courier",
        textColor=C_TEXT, backColor=C_CODE_BG,
        spaceAfter=2, leftIndent=24,
        borderPadding=(2, 3, 2, 3),
    )
    styles["badge"] = ParagraphStyle(
        "badge", fontSize=7, fontName="Helvetica-Bold",
        textColor=C_WHITE, backColor=C_TYPE_BG,
        spaceAfter=2, leftIndent=8,
        borderPadding=(1, 4, 1, 4),
    )
    styles["meta_key"] = ParagraphStyle(
        "meta_key", fontSize=9, fontName="Helvetica-Bold",
        textColor=C_PRIMARY,
    )
    styles["meta_val"] = ParagraphStyle(
        "meta_val", fontSize=9, fontName="Helvetica",
        textColor=C_TEXT,
    )
    return styles


def kv(styles, key, value, code=False):
    items = [Paragraph(f"{key}:", styles["kv_key"])]
    style = styles["code"] if code else styles["kv_val"]
    items.append(Paragraph(str(value), style))
    return items


def type_badge(styles, type_val):
    types = [type_val] if isinstance(type_val, str) else type_val
    label = "  ".join(types)
    return [Paragraph(label, styles["badge"])]


def render_property(styles, name, prop, indent=0, is_required=False):
    items = []
    req_tag = ' <font color="#C0392B">[required]</font>' if is_required else ""
    items.append(Paragraph(f"{'&nbsp;' * indent * 2}{name}{req_tag}", styles["prop_name"]))

    ref = prop.get("$ref", "")
    if ref:
        items += kv(styles, "$ref", ref)

    title = prop.get("title", "")
    if title:
        items += kv(styles, "title", title)

    type_val = prop.get("type")
    if type_val:
        items += type_badge(styles, type_val)

    desc = prop.get("description", "")
    if desc:
        items.append(Paragraph(desc, styles["description"]))

    if "pattern" in prop:
        items += kv(styles, "pattern", prop["pattern"], code=True)

    if "format" in prop:
        items += kv(styles, "format", prop["format"])

    enum_vals = prop.get("enum", [])
    if enum_vals:
        items += kv(styles, "enum", ", ".join(str(v) for v in enum_vals))

    for k in ("minimum", "maximum", "minLength", "maxLength", "minItems", "maxItems", "const"):
        if k in prop:
            items += kv(styles, k, prop[k])

    examples = prop.get("examples", [])
    if examples:
        items += kv(styles, "examples", ", ".join(str(e) for e in examples[:5]))

    for combo in ("allOf", "anyOf", "oneOf"):
        if combo in prop:
            items += kv(styles, combo, f"{len(prop[combo])} variants")

    if "items" in prop:
        itm = prop["items"]
        if "$ref" in itm:
            items += kv(styles, "items.$ref", itm["$ref"])
        elif "type" in itm:
            items += kv(styles, "items.type", itm["type"])

    nested = prop.get("properties", {})
    if nested and indent < 3:
        items.append(Paragraph(f"Properties of '{name}':", styles["section3"]))
        req_fields = prop.get("required", [])
        for pname, pdef in nested.items():
            items += render_property(styles, pname, pdef,
                                     indent=indent + 1,
                                     is_required=pname in req_fields)

    return items


def render_definition(styles, name, defn):
    items = [Paragraph(name, styles["section2"])]

    title = defn.get("title", "")
    if title:
        items += kv(styles, "title", title)

    type_val = defn.get("type")
    if type_val:
        items += type_badge(styles, type_val)

    desc = defn.get("description", "")
    if desc:
        items.append(Paragraph(desc, styles["description"]))

    if "pattern" in defn:
        items += kv(styles, "pattern", defn["pattern"], code=True)

    if "format" in defn:
        items += kv(styles, "format", defn["format"])

    enum_vals = defn.get("enum", [])
    if enum_vals:
        items += kv(styles, "enum", ", ".join(str(v) for v in enum_vals))

    for combo in ("allOf", "anyOf", "oneOf"):
        if combo in defn:
            entries = defn[combo]
            items += kv(styles, combo, f"{len(entries)} variants")
            for i, entry in enumerate(entries[:10]):
                if "$ref" in entry:
                    items += kv(styles, f"  [{i}] $ref", entry["$ref"])

    req_fields = defn.get("required", [])
    nested = defn.get("properties", {})
    if nested:
        items.append(Paragraph("Properties:", styles["section3"]))
        for pname, pdef in nested.items():
            items += render_property(styles, pname, pdef,
                                     indent=1,
                                     is_required=pname in req_fields)

    if "items" in defn:
        itm = defn["items"]
        if "$ref" in itm:
            items += kv(styles, "items.$ref", itm["$ref"])
        elif "type" in itm:
            items += kv(styles, "items.type", itm["type"])

    items.append(Spacer(1, 3 * mm))
    return items


def add_header_block(styles, schema):
    """Returns flowables for the cover page (plain colored table)."""
    cover_rows = [
        [Paragraph("CycloneDX", styles["cover_title"])],
        [Paragraph("Bill of Materials Standard v1.7", styles["cover_sub"])],
        [Paragraph("JSON Schema Reference", styles["cover_label"])],
    ]
    cover_table = Table(cover_rows, colWidths=[170 * mm])
    cover_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_PRIMARY),
        ("ALIGN",      (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    meta_data = [
        ["Schema ID:",  schema.get("$id", "—")],
        ["Draft:",      schema.get("$schema", "—")],
        ["License:",    "Apache License 2.0"],
        ["Source:",     "github.com/CycloneDX/specification"],
    ]
    required = schema.get("required", [])
    if required:
        meta_data.append(["Required fields:", ", ".join(required)])

    meta_rows = [
        [Paragraph(r[0], styles["meta_key"]), Paragraph(r[1], styles["meta_val"])]
        for r in meta_data
    ]
    meta_table = Table(meta_rows, colWidths=[45 * mm, 125 * mm])
    meta_table.setStyle(TableStyle([
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))

    flowables = [
        cover_table,
        Spacer(1, 8 * mm),
        meta_table,
        PageBreak(),
    ]

    desc = schema.get("description", "")
    if desc:
        ps = ParagraphStyle("cover_desc", fontSize=9, fontName="Helvetica-Oblique",
                            textColor=C_MUTED, spaceAfter=3)
        flowables.insert(2, Spacer(1, 4 * mm))
        flowables.insert(3, Paragraph(desc, ps))

    return flowables


def build_pdf(schema):
    doc = SimpleDocTemplate(
        OUTPUT_PATH,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="CycloneDX BOM 1.7 JSON Schema Reference",
        author="CycloneDX",
        subject="JSON Schema Reference",
    )

    styles = make_styles()
    story = []

    # Cover
    story += add_header_block(styles, schema)

    # Top-level properties
    story.append(Paragraph("Top-Level Properties", styles["section1"]))
    story.append(Spacer(1, 3 * mm))

    properties = schema.get("properties", {})
    required_fields = schema.get("required", [])
    for pname, pdef in properties.items():
        block = render_property(styles, pname, pdef,
                                indent=0,
                                is_required=pname in required_fields)
        story += block
        story.append(Spacer(1, 2 * mm))

    # Definitions
    defs = schema.get("$defs", schema.get("definitions", {}))
    if defs:
        story.append(PageBreak())
        story.append(Paragraph("Type Definitions ($defs)", styles["section1"]))
        story.append(Paragraph(
            f"This schema defines {len(defs)} reusable type definitions.",
            ParagraphStyle("note", fontSize=8, fontName="Helvetica-Oblique",
                           textColor=C_MUTED, spaceAfter=4),
        ))
        story.append(Spacer(1, 3 * mm))

        for def_name, def_body in defs.items():
            block = render_definition(styles, def_name, def_body)
            story += block

    doc.build(story)
    print(f"PDF written to {OUTPUT_PATH}")


if __name__ == "__main__":
    with open(SCHEMA_PATH) as f:
        schema = json.load(f)
    build_pdf(schema)
