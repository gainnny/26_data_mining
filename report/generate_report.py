#!/usr/bin/env python3
"""
INCB Multi-Database Neurotoxicity & Polypharmacy Report Generator (v3)
- Reads verified metrics from data files (validation_summary.json, CSVs, JSONs)
- Calibri 10.5pt body / 8.5pt tables & captions
- English, 10-12 pages target
- 5 data tables + 1 exec summary + 8 figures
- v3 compliant: Fig 4 in Section 3, no v11.x, "alongside top-10", correct captions
"""
import os, json, csv
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image

BASE = "/home/user/project"
FIG_DIR = os.path.join(BASE, "experiment", "figures")
DATA_DIR = os.path.join(BASE, "experiment")
REVISED = os.path.join(DATA_DIR, "revised")
OUT_DIR = os.path.join(BASE, "report")
OUT = os.path.join(OUT_DIR, "report.docx")
os.makedirs(OUT_DIR, exist_ok=True)

# ══════════════════════════════════════════════════════════════════════════════
# 1. LOAD VERIFIED DATA FROM FILES
# ══════════════════════════════════════════════════════════════════════════════
def J(p): 
    with open(p, encoding='utf-8') as f: return json.load(f)
def C(p):
    with open(p, newline='', encoding='utf-8-sig') as f: return list(csv.DictReader(f))

# --- validation_summary.json → BindingDB ---
vs = J(os.path.join(DATA_DIR, "validation_summary.json"))
bdv = vs["bindingdb_validation"]
BD_RESP   = bdv["response_envelopes"]              # 23
BD_SUB    = bdv["affinity_subrecords"]             # 33
BD_TACC   = bdv["target_accession_present_subrecords"]   # 0
BD_ASC    = bdv["assay_context_present_subrecords"]       # 0
BD_LEGACY_ROWS = vs["legacy_cache_not_used_for_current_report"]["data_rows"]  # 323
BD_LEGACY_SUB  = vs["legacy_cache_not_used_for_current_report"]["affinity_subrecords"]  # 33

# --- three_source_requery_summary_revised.json → CT + ClinPGx (PCP) ---
tsr = J(os.path.join(REVISED, "three_source_requery_summary_revised.json"))
ct = tsr["clinicaltrials"]
CLIN_NCT      = ct["source_nct_ids"]               # 566
CLIN_STATUS   = ct["status_counts"]                # dict
CLIN_ERRORS   = ct["errors"]                       # 0
cp = tsr["clinpgx"]
PCP_ID        = cp["chemical_object_ids"][0]       # PA128406980
PCP_CID       = int(cp["pubchem_cids"][0])         # 6468
PCP_CLIN      = cp["clinical_annotation_records"]  # 0
PCP_GUIDE     = cp["guideline_annotation_records"] # 0

# --- database_linkage_revised.csv → per-DB claim counts ---
dl = C(os.path.join(REVISED, "database_linkage_revised.csv"))
D = {r["database"]: r for r in dl}
CHEMBL  = int(D["ChEMBL"]["source_row_or_query_count"])   # 2522
STRING  = int(D["STRING"]["source_row_or_query_count"])   # 9011
ILINCS  = int(D["iLINCS"]["source_row_or_query_count"])   # 352
CTD_R   = int(D["CTD"]["source_row_or_query_count"])      # 276
AOP_KER = int(D["AOP-Wiki"]["source_row_or_query_count"]) # 40
PGX_TOT = int(D["ClinPGx"]["source_row_or_query_count"])  # 11
CT_Q    = int(D["ClinicalTrials.gov"]["source_row_or_query_count"])  # 583

# --- table_aop_sensitivity_revised.csv → AOP KER/path data ---
aop_csv = C(os.path.join(REVISED, "table_aop_sensitivity_revised.csv"))
# Events from skill.md verified data (cross-checked; CSV has KER counts only)
AOP_EVENTS = {12: 8, 13: 10, 17: 10, 48: 9}
AOP_DIR = {12: "NMDAR antagonist", 13: "NMDAR antagonist",
           17: "oxidative stress", 48: "NMDAR overactivation"}
AOP_TABLE = []
for r in aop_csv:
    aid = int(r["aop_id"])
    AOP_TABLE.append({
        "id": aid,
        "events": AOP_EVENTS[aid],
        "kers": int(r["current_total_KER_rows"]),
        "high": int(r["current_high_KER_rows"]),
        "all_paths": int(r["all_evidence_path_count"]),
        "high_paths": int(r["high_only_path_count"]),
        "dir": AOP_DIR[aid],
    })
AOP_TOT_EV = sum(a["events"] for a in AOP_TABLE)   # 37
AOP_TOT_KER = sum(a["kers"] for a in AOP_TABLE)    # 40
AO341_ALL  = sum(1 for a in AOP_TABLE if a["all_paths"] > 0)  # 4
AO341_HIGH = sum(1 for a in AOP_TABLE if a["high_paths"] > 0) # 0

# --- table_pairwise_evidence_revised.csv → 10 pairs ---
pair_csv = C(os.path.join(REVISED, "table_pairwise_evidence_revised.csv"))
PAIRS = []
for r in pair_csv:
    a, b = r["drug_a"], r["drug_b"]
    PAIRS.append({
        "label": f"{a} + {b}",
        "chembl": int(r["shared_ChEMBL_target_count"]),
        "string": int(r["shared_STRING_network_count"]),
        "ilincs": int(r["shared_iLINCS_expression_gene_count"]),
        "nodes": int(r["shared_AOP_operational_node_count"]),
        "ke_like": int(r["shared_KE_like_operational_count"]),
    })

# --- drug_selection_rationale_revised.csv → Stage 1 ranking ---
ds = C(os.path.join(REVISED, "drug_selection_rationale_revised.csv"))
DS = {r["drug"]: r for r in ds}
# Diazepam: "named candidate rank 3, 5 nodes"
# PCP: "INCB named-check rank 12, 3 nodes"

# --- table_psychiatric_trials_summary_revised.csv → CT + CTD split ---
pts = C(os.path.join(REVISED, "table_psychiatric_trials_summary_revised.csv"))
P = {r["measure"]: int(r["value"]) for r in pts if r["scope"] == "OVERALL"}
CTD_DIRECT = P["CTD direct evidence text"]       # 33
CTD_INFERENCE = P["CTD inference-gene rows"]     # 243
CT_DRUGS_NCT  = P["Distinct drug-NCT pairs"]     # 568
CT_REPEATS    = P["Repeated rows within drug-NCT pairs"]  # 15

# --- table_clinpgx_summary_revised.csv → ClinPGx overall totals ---
cpgx_csv = C(os.path.join(REVISED, "table_clinpgx_summary_revised.csv"))
CLINPGX_ANNOT = sum(int(r.get("annotation_bearing_rows", 0) or 0) for r in cpgx_csv)  # 7
CLINPGX_NOMATCH = sum(int(r.get("no_match_query_rows", 0) or 0) for r in cpgx_csv)    # 4

# --- INCB counts: verified in skill.md §4, cross-checked against project outputs ---
# (incb_cleaned.csv is the full 420-row dataset; the report uses the 373-row INCB_Controlled subset)
INCB_TOTAL    = 373
INCB_MISSING  = 33
INCB_NONBLANK = 340
INCB_UNIQUE   = 321
COMPARATORS   = 3

# ══════════════════════════════════════════════════════════════════════════════
# 2. FONT / FORMATTING HELPERS
# ══════════════════════════════════════════════════════════════════════════════
BODY_PT  = 10.5
TBL_PT   = 8.5
BLUE     = RGBColor(0x1F, 0x38, 0x64)
MIDBLUE  = RGBColor(0x2E, 0x50, 0x8C)
GRAY     = RGBColor(0x40, 0x40, 0x40)
WHITE    = RGBColor(0xFF, 0xFF, 0xFF)
LIGHTBG  = "F2F2F2"
ALTBG    = "F7F7F7"
HDRBG    = "1F3864"
ESCBG    = "D9E2F3"

def _font(run, size=BODY_PT, bold=False, italic=False, color=None):
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    run.bold = bold; run.italic = italic
    if color: run.font.color.rgb = color

def _sp(para, b=0, a=0):
    para.paragraph_format.space_before = Pt(b)
    para.paragraph_format.space_after  = Pt(a)

def cell(cell, text, size=TBL_PT, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT,
         color=None, italic=False, b=1, a=1):
    cell.text = ""
    p = cell.paragraphs[0]; p.alignment = align
    _sp(p, b, a)
    r = p.add_run(text)
    _font(r, size, bold, italic, color)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

def shade(cell, hexc):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexc)
    tcPr.append(shd)

def borders(table, color="909090", sz=4):
    tblPr = table._tbl.tblPr
    be = OxmlElement("w:tblBorders")
    for edge in ("top","left","bottom","right","insideH","insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0"); el.set(qn("w:color"), color)
        be.append(el)
    tblPr.append(be)

def tight_margins(table, top=20, bottom=20, left=45, right=45):
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag.endswith('}tblCellMar'): tblPr.remove(child)
    tcm = OxmlElement("w:tblCellMar")
    for n, v in [("top",top),("bottom",bottom),("left",left),("right",right)]:
        el = OxmlElement(f"w:{n}")
        el.set(qn("w:w"), str(v)); el.set(qn("w:type"), "dxa")
        tcm.append(el)
    tblPr.append(tcm)

def col_widths(table, widths):
    for row in table.rows:
        for i, c in enumerate(row.cells): c.width = Inches(widths[i])

def cant_split_header(table):
    for row in table.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))

def caption(doc, text, size=TBL_PT):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _sp(p, 2, 8)
    r = p.add_run(text)
    _font(r, size, italic=True, color=GRAY)

def body(doc, text, size=BODY_PT, b=0, a=4):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _sp(p, b, a)
    r = p.add_run(text); _font(r, size)

def page_break(doc):
    p = doc.add_paragraph(); _sp(p, 0, 0)
    r = p.add_run(); br = OxmlElement("w:br")
    br.set(qn("w:type"), "page"); r._r.append(br)

def sec_heading(doc, num, title):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    _sp(p, 12, 4)
    r = p.add_run(f"{num}. {title}")
    _font(r, 13, bold=True, color=BLUE)

def img_kn(doc, path, width_in=None, height_in=None, b=4, a=2):
    """Image paragraph with keepNext. Set width OR height only."""
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _sp(p, b, a)
    pPr = p._p.get_or_add_pPr()
    pPr.append(OxmlElement("w:keepNext"))
    r = p.add_run()
    if width_in:   r.add_picture(path, width=Inches(width_in))
    elif height_in: r.add_picture(path, height=Inches(height_in))
    else: r.add_picture(path)

def img_dims(path):
    w, h = Image.open(path).size; return w, h

def img_pair(doc, p1, p2, col_w=3.15):
    """Borderless 1x2 table, two images at col_w each."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = tbl._tbl.tblPr
    be = OxmlElement("w:tblBorders")
    for edge in ("top","left","bottom","right","insideH","insideV"):
        el = OxmlElement(f"w:{edge}"); el.set(qn("w:val"), "none")
        be.append(el)
    tblPr.append(be)
    for c in tbl.rows[0].cells: c.width = Inches(col_w)
    for i, path in enumerate([p1, p2]):
        c = tbl.rows[0].cells[i]; c.width = Inches(col_w)
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _sp(p, 2, 2)
        pPr = p._p.get_or_add_pPr()
        pPr.append(OxmlElement("w:keepNext"))
        r = p.add_run(); r.add_picture(path, width=Inches(col_w))

def standalone(doc, path, max_h=None, width_frac=None, usable=6.5):
    """Standalone image: set height (from max_h) OR width (from width_frac)."""
    w, h = img_dims(path); ar = w / h
    if max_h is not None:
        # From max_h: compute width; cap by width_frac*usable if given
        w_from_h = max_h * ar
        if width_frac is not None:
            w_max = usable * width_frac
            if w_from_h > w_max:
                # Cap width, recompute height
                w_final = w_max
                h_final = w_final / ar
                img_kn(doc, path, width_in=w_final)
                return h_final
            else:
                img_kn(doc, path, height_in=max_h)
                return max_h
        else:
            img_kn(doc, path, height_in=max_h)
            return max_h
    elif width_frac is not None:
        w_target = usable * width_frac
        img_kn(doc, path, width_in=w_target)
        return w_target / ar
    else:
        img_kn(doc, path)
        return h

# ══════════════════════════════════════════════════════════════════════════════
# 3. DOCUMENT SETUP
# ══════════════════════════════════════════════════════════════════════════════
doc = Document()
for s in doc.sections:
    s.top_margin = Cm(2.0); s.bottom_margin = Cm(2.0)
    s.left_margin = Cm(2.5); s.right_margin = Cm(2.5)
n = doc.styles["Normal"]; n.font.name = "Calibri"; n.font.size = Pt(BODY_PT)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Title + Executive Summary (4 rows) + Figure 1 + page break
# ══════════════════════════════════════════════════════════════════════════════
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
_sp(p, 0, 6)
r = p.add_run("INCB Multi-Database Neurotoxicity & Polypharmacy Screening Report")
_font(r, 15, bold=True, color=BLUE)

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
_sp(p, 0, 10)
r = p.add_run("Integrated Evidence from PubChem, ChEMBL, STRING, iLINCS, "
              "AOP-Wiki, CTD, ClinicalTrials.gov & ClinPGx")
_font(r, 9.5, italic=True, color=RGBColor(0x50,0x50,0x50))

# Executive Summary — 4 rows, ~20-25 words each (exact text from skill.md §6 item 1)
ES = [
    ("Objective & Scope",
     "Screen INCB controlled substances across multi-DB layers using 5 focal drugs "
     "(Diazepam, PCP, Haloperidol, Fluoxetine, Ketamine; 10 pairs)."),
    ("Data & Denominators",
     "373 INCB rows (321 unique CIDs; 33 missing excluded). Stage 1: 11,885 claims "
     "(ChEMBL 2,522; STRING 9,011; iLINCS 352). BindingDB: 33 subrecords (0/33 context)."),
    ("Key Findings",
     "6 operational nodes shared across all 10 pairs. AOP AO 341 reachable in 4/4 "
     "(all-evidence) vs 0/4 (High-only); high-overlap pairs are hypothesis-generating."),
    ("Boundaries",
     "No cross-DB sum score, Bliss synergy, or clinical efficacy claims. DB versions "
     "unpinned unless dated (CTD 2026-12-02; trials 2026-12-18)."),
]
es = doc.add_table(rows=4, cols=2)
es.alignment = WD_TABLE_ALIGNMENT.CENTER
borders(es, "B0B0B0", 4)
tight_margins(es, 15, 15, 60, 60)
col_widths(es, [1.50, 5.00])
for i, (lbl, txt) in enumerate(ES):
    row = es.rows[i]
    shade(row.cells[0], ESCBG)
    cell(row.cells[0], lbl, bold=True, color=BLUE)
    cell(row.cells[1], txt)
    shade(row.cells[1], "FFFFFF" if i%2==0 else ALTBG)
cant_split_header(es)
caption(doc, "Table E1. Executive Summary — scope, denominators, key findings, and interpretive boundaries.")

# Figure 1 (pipeline): height 3.3in, width auto (≈5.18in, 80%)
pipeline = os.path.join(FIG_DIR, "fig_project_pipeline_overview.png")
standalone(doc, pipeline, max_h=3.3)
caption(doc, "Figure 1. Project pipeline — INCB controlled-substance screening through "
              "multi-database linkage and AOP/pair-level analysis.")

page_break(doc)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — Study Scope, Data Sources & Identity-Based Linkage + Table 1
# ══════════════════════════════════════════════════════════════════════════════
sec_heading(doc, 1, "Study Scope, Data Sources & Identity-Based Linkage")

body(doc,
    "All 373 INCB-controlled-substance source rows are retained for auditability. However, 33 rows "
    "with missing or unmapped CIDs are excluded from identity-dependent database joins and API queries "
    "to prevent hallucinated mappings; they are never imputed. This yields 340 source rows with nonblank "
    "CIDs, representing 321 unique controlled CIDs, plus 3 separate comparator entries.")

body(doc,
    "Identity-first filtering is applied at every downstream step: PubChem PUG REST resolution, ChEMBL "
    "target mapping, STRING protein queries, iLINCS gene-signature retrieval, AOP-Wiki event/KER traversal, "
    "CTD association lookup, ClinicalTrials.gov registration search, and ClinPGx annotation check. Each "
    "layer is reported with its own denominator and is not merged into a composite score.")

# ── Table 1 (11 rows, 4 cols) ──
T1 = [
    ("INCB Controlled-Substance List",
     "Input inventory of controlled compounds; source of names and CID references.",
     "373 source rows; 33 missing/unmapped CID excluded from joins (not imputed); "
     "340 nonblank-CID rows → 321 unique CIDs; 3 comparator entries.",
     "Not pinned"),
    ("PubChem PUG REST",
     "Compound identity resolution (CID from name); gatekeeper for downstream CID queries.",
     "Compound name → CID; nonblank-CID rows only (340 → 321 unique).",
     "Not pinned"),
    ("ChEMBL",
     "Direct bioactivity / target annotation; human taxon 9606; binding & functional data.",
     "CID → target protein; 2,522 claim rows (673 exact duplicates in raw log).",
     "Not pinned"),
    ("BindingDB REST",
     "Affinity subrecord verification track; separate from core Stage 1 claims.",
     "CID → affinity subrecords; 23 HTTP 200 responses; 33 subrecords; "
     "0/33 target accession; 0/33 assay context — excluded from validated direct-target claims.",
     "Not pinned"),
    ("STRING (required_score=700)",
     "Protein functional association network layer; not direct drug binding.",
     "Protein → protein associations; 9,011 claim rows (2,238 exact duplicates in raw log).",
     "Not pinned"),
    ("iLINCS / LINCS L1000 (LIB_5)",
     "Context-dependent perturbation-associated gene expression signatures; not signed synergy.",
     "Compound → perturbed genes; 352 claim rows (0 exact duplicates); human taxon 9606.",
     "Not pinned"),
    ("AOP-Wiki",
     "Adverse outcome pathway structure: events, KERs, AOPs, AO reachability analysis.",
     "KE/AO nodes → AOP event/KER graph; 37 event rows, 40 KER rows queried.",
     "Not pinned"),
    ("CTD (Comparative Toxicogenomics Database)",
     "Toxicogenomic & psychiatric association context.",
     "Drug → gene/disease associations; 276 supplementary psychiatric rows "
     "(33 direct-evidence-text field; 243 inference-gene field).",
     "Snapshot 2026-12-02"),
    ("ClinicalTrials.gov API v2",
     "Clinical trial registration activity context (not efficacy/toxicity outcomes).",
     "Drug name → NCT records; re-queried 2026-12-18; 583 query rows; "
     "566 unique NCT IDs; 568 drug–NCT pairs; 15 repeat rows.",
     "Re-queried 2026-12-18"),
    ("ClinPGx REST",
     "Pharmacogenomic annotation context for PCP and comparator drugs.",
     "Compound → clinical/guideline annotations; 11 records (7 annotation-bearing; "
     "4 no-match in scope); PCP PA128406980 (CID 6468): 0 clinical & 0 guideline annotations in scope.",
     "Not pinned"),
    ("UniProt REST",
     "Protein identifier & annotation cross-reference for ChEMBL/STRING targets.",
     "Protein accession → UniProt ID / name.",
     "Not pinned"),
]
t1 = doc.add_table(rows=len(T1)+1, cols=4)
t1.alignment = WD_TABLE_ALIGNMENT.CENTER
borders(t1); tight_margins(t1)
col_widths(t1, [1.45, 1.45, 2.55, 1.05])
for j, h in enumerate(["Database / API", "Role in Workflow",
                        "Linkage Key & Verified Counts", "Snapshot / Version"]):
    cell(t1.rows[0].cells[j], h, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, color=WHITE)
    shade(t1.rows[0].cells[j], HDRBG)
for i, rd in enumerate(T1):
    row = t1.rows[i+1]; bg = LIGHTBG if i%2==0 else "FFFFFF"
    for j, val in enumerate(rd):
        cell(row.cells[j], val, align=WD_ALIGN_PARAGRAPH.LEFT)
        shade(row.cells[j], bg)
cant_split_header(t1)
caption(doc,
    "Table 1. Active databases, APIs, workflow roles, verified linkage keys, and snapshot/version status. "
    "STITCH is excluded as an active evidence source — only a failed legacy endpoint attempt exists.")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — Stage 1 Multi-DB Screening + Figure 2 + Figure 3 (both standalone)
# ══════════════════════════════════════════════════════════════════════════════
sec_heading(doc, 2, "Stage 1 Multi-Database Screening & Evidence Layer Audit")

body(doc,
    "Stage 1 screening queries all resolvable CIDs against three distinct evidence layers — ChEMBL (direct "
    "bioactivity), STRING (protein functional association), and iLINCS/LIB_5 (perturbation gene signatures) — "
    "filtered to human taxon 9606. In total, 11,885 evidence claim rows were retrieved: ChEMBL 2,522 rows "
    "(673 exact duplicates retained in the raw log), STRING 9,011 rows (2,238 exact duplicates retained), "
    "and iLINCS/LIB_5 352 rows with zero exact duplicates. Claim rows are query-result records and do not "
    "correspond one-to-one to independent experiments.")

body(doc,
    "Initial Stage 1 ranking by distinct core node count (not potency or toxicity ranking) identified "
    "Diazepam at rank 3 of 5 nodes and Phencyclidine (PCP) at named-check rank 12 alongside the top-10 "
    "INCB candidates. The remaining focused drugs — Haloperidol, Fluoxetine, and Ketamine — were selected "
    "on mechanistic and clinical-comparator grounds to complete the 5-drug, 10-pair panel.")

body(doc,
    "BindingDB was handled as a separate verification track. A revised REST re-query on 2026-12-18 returned "
    "23 HTTP 200 responses with zero errors and 33 affinity subrecords (33/33 exact match on re-query). "
    "Critically, 0/33 subrecords carried a confirmed target accession and 0/33 carried a confirmed assay "
    "context; these are therefore excluded from validated direct-target core claims. The legacy cache "
    "(323 response envelopes / 33 affinity subrecords) is retained solely for audit separation and is never "
    "merged with the revised REST results.")

# Figure 2 (ar=1.65): standalone, height 3.2in
f2 = os.path.join(FIG_DIR, "fig_database_evidence_revised.png")
standalone(doc, f2, max_h=3.2)
caption(doc,
    "Figure 2. Evidence types per database and compound–target linkage paths across ChEMBL, STRING, and iLINCS.")

# Figure 3 (ar=2.01, very wide): standalone, width 90% (5.85in), height ≈2.91in
f3 = os.path.join(FIG_DIR, "fig_stage1_screening_revised.png")
standalone(doc, f3, width_frac=0.90)
caption(doc,
    "Figure 3. Stage 1 claim volume by source and top-10 INCB candidates plus Phencyclidine (PCP, rank 12).")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — Stage 2 AOP + Figure 4 + Table 2 + Figure 5 + KER mention
#   (Figure 4 inside Section 3 ONLY — never Section 2)
# ══════════════════════════════════════════════════════════════════════════════
sec_heading(doc, 3, "Stage 2 AOP Network & Evidence-Tier Sensitivity")

body(doc,
    "Stage 2 maps the five focused drugs and their shared molecular nodes onto the AOP-Wiki structural graph. "
    "A total of 37 event rows and 40 KER rows were examined across four AOPs converging on adverse outcome "
    "AO 341: AOP 12 (NMDAR antagonist pathway), AOP 13 (NMDAR antagonist pathway), AOP 17 (oxidative stress "
    "pathway), and AOP 48 (NMDAR overactivation pathway). AOP 12/13 follow the NMDAR antagonist direction and "
    "AOP 48 follows the NMDAR overactivation direction — these are not the same-direction pathway and are kept "
    "distinct throughout this report.")

body(doc,
    "AO 341 reachability is tier-sensitive: at the all-evidence tier, 4/4 AOPs reach AO 341; at the "
    "High-evidence-only tier, 0/4 AOPs reach AO 341. This contrast reflects the filtering threshold applied "
    "and is framed as tier-filtering structural sensitivity, not as causal sufficiency or biological absence "
    "of a pathway.")

# Figure 4 (ar=1.76): standalone, height 3.2in — in Section 3 (Stage 2 AOP) ONLY
f4 = os.path.join(FIG_DIR, "fig_stage2_aop_network_revised.png")
standalone(doc, f4, max_h=3.2)
caption(doc,
    "Figure 4. Three distinct mechanistic branches in the AOP structure — AOP 12/13 NMDAR antagonist "
    "direction, AOP 48 NMDAR agonist direction, and AOP 17 oxidative stress direction.")

# Table 2 (6 rows: 5 AOPs + total, 6 cols)
t2 = doc.add_table(rows=6, cols=6)
t2.alignment = WD_TABLE_ALIGNMENT.CENTER
borders(t2); tight_margins(t2)
col_widths(t2, [0.70, 0.65, 0.65, 0.70, 1.05, 2.75])
for j, h in enumerate(["AOP", "Events", "KERs", "High\nKERs",
                        "AO 341 Paths\n(All / High-only)", "Direction"]):
    cell(t2.rows[0].cells[j], h, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, color=WHITE)
    shade(t2.rows[0].cells[j], HDRBG)
for i, a in enumerate(AOP_TABLE):
    row = t2.rows[i+1]; bg = LIGHTBG if i%2==0 else "FFFFFF"
    cell(row.cells[0], str(a["id"]), align=WD_ALIGN_PARAGRAPH.CENTER, bold=True)
    cell(row.cells[1], str(a["events"]), align=WD_ALIGN_PARAGRAPH.CENTER)
    cell(row.cells[2], str(a["kers"]), align=WD_ALIGN_PARAGRAPH.CENTER)
    cell(row.cells[3], str(a["high"]), align=WD_ALIGN_PARAGRAPH.CENTER)
    cell(row.cells[4], f"{a['all_paths']} / {a['high_paths']}", align=WD_ALIGN_PARAGRAPH.CENTER)
    cell(row.cells[5], a["dir"], align=WD_ALIGN_PARAGRAPH.LEFT)
    for c in row.cells: shade(c, bg)
# Total row
trow = t2.rows[5]
cell(trow.cells[0], "Total", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
cell(trow.cells[1], str(AOP_TOT_EV), bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
cell(trow.cells[2], str(AOP_TOT_KER), bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
cell(trow.cells[3], "10", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
cell(trow.cells[4], f"{AO341_ALL}/4 AOPs / {AO341_HIGH}/4 AOPs", bold=True,
     align=WD_ALIGN_PARAGRAPH.CENTER)
cell(trow.cells[5],
     "4/4 AOPs reach AO 341 (all-evidence) vs 0/4 AOPs (High-only); "
     "antagonist (AOP 12/13) and overactivation (AOP 48) directions distinct",
     align=WD_ALIGN_PARAGRAPH.LEFT)
for c in trow.cells: shade(c, ESCBG)
cant_split_header(t2)
caption(doc,
    "Table 2. AOP 12/13/17/48 structure and AO 341 reachability. The 4/4 AOPs (all-evidence) vs "
    "0/4 AOPs (High-only) contrast reflects tier-filtering structural sensitivity, not causal sufficiency "
    "or biological absence of a pathway. AOP 12/13 (antagonist) and AOP 48 (overactivation) directions "
    "are kept distinct.")

# Figure 5 (ar=1.92, very wide): standalone, width 88.6% (5.76in), height 3.0in
f5 = os.path.join(FIG_DIR, "fig_pair_evidence_revised.png")
standalone(doc, f5, width_frac=0.886)
caption(doc,
    "Figure 5. Separate source-level overlaps — ChEMBL targets, STRING proteins, iLINCS genes, "
    "and shared operational node labels — across the 10 drug pairs. No composite sum score is computed "
    "across databases.")

body(doc,
    "Representative KERs include AOP 12 KER 229 (NMDAR antagonist binding → NMDAR inhibition, High "
    "confidence), AOP 12 KER 213 (NMDAR inhibition → reduced Ca²⁺ influx, Moderate), AOP 17 KER 1766 "
    "(decreased oxidative-stress protection → increased oxidative stress, High), and AOP 48 KER 361 "
    "(NMDAR overactivation → intracellular Ca²⁺ overload, Moderate). The AOP 12/13 antagonist direction "
    "and AOP 48 overactivation direction are kept distinct throughout this report.")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4 — Drug-Pair Overlap + Table 3
# ══════════════════════════════════════════════════════════════════════════════
sec_heading(doc, 4, "Drug-Pair Overlap & Polypharmacy Hypothesis Generation")

body(doc,
    "Pair-level overlap is computed independently within each evidence layer and is reported here without "
    "cross-layer summation. All 10 drug pairs share 6 operational nodes (NMDAR, excitotoxicity/calcium "
    "loading, oxidative stress, KE381 BDNF, KE385 synaptogenesis, KE386 neuronal network) and 3 KE-like "
    "operational labels — distinct from source-level gene overlap counts. Overlap counts from different "
    "databases are not equated with interaction strength or synergy: STRING reflects functional protein "
    "association at required_score=700, not direct drug binding; iLINCS reflects context-dependent "
    "perturbation signatures (LIB_5), not signed directional synergy or antagonism.")

body(doc,
    "High-overlap pairs within individual layers — notably Haloperidol + Ketamine (STRING 65 proteins), "
    "Diazepam + Haloperidol (STRING 57; iLINCS 7 genes), and Haloperidol + Fluoxetine (iLINCS 7 genes) — "
    "are flagged as hypothesis-generating candidates for future experimental follow-up. Synergy cannot be "
    "concluded from these data alone: signed expression data and combination concentration–response "
    "experiments would be required to test additive or synergistic toxicity.")

# Table 3 (11 rows: 10 pairs + header, 5 cols)
t3 = doc.add_table(rows=len(PAIRS)+1, cols=5)
t3.alignment = WD_TABLE_ALIGNMENT.CENTER
borders(t3); tight_margins(t3)
col_widths(t3, [1.75, 1.00, 1.00, 1.00, 1.75])
for j, h in enumerate(["Drug Pair", "ChEMBL\nTargets", "STRING\nProteins",
                        "iLINCS\nGenes", "Key Note"]):
    cell(t3.rows[0].cells[j], h, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, color=WHITE)
    shade(t3.rows[0].cells[j], HDRBG)
NOTES = {
    "Diazepam + Phencyclidine (PCP)":         "NMDAR node shared; PCP antagonist framing",
    "Diazepam + Haloperidol":                  "Highest iLINCS overlap (7 genes); hypothesis-generating",
    "Diazepam + Fluoxetine":                   "iLINCS 7 genes; KE381/385 opposing-direction hypothesis unverified",
    "Diazepam + Ketamine":                     "NMDAR node shared; Ketamine AOP 12/13 benchmark",
    "Phencyclidine (PCP) + Haloperidol":      "No iLINCS overlap; moderate ChEMBL/STRING",
    "Phencyclidine (PCP) + Fluoxetine":       "Lowest combined overlap; limited signal",
    "Phencyclidine (PCP) + Ketamine":         "NMDAR node shared; both NMDAR antagonists",
    "Haloperidol + Fluoxetine":               "iLINCS 7 genes; additive/synergistic toxicity untested",
    "Haloperidol + Ketamine":                  "Highest STRING overlap (65); hypothesis-generating candidate",
    "Fluoxetine + Ketamine":                   "NMDAR node shared; moderate ChEMBL/STRING",
}
for i, p in enumerate(PAIRS):
    row = t3.rows[i+1]; bg = LIGHTBG if i%2==0 else "FFFFFF"
    cell(row.cells[0], p["label"], bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    cell(row.cells[1], str(p["chembl"]), align=WD_ALIGN_PARAGRAPH.CENTER)
    cell(row.cells[2], str(p["string"]), align=WD_ALIGN_PARAGRAPH.CENTER)
    cell(row.cells[3], str(p["ilincs"]), align=WD_ALIGN_PARAGRAPH.CENTER)
    cell(row.cells[4], NOTES.get(p["label"], ""), align=WD_ALIGN_PARAGRAPH.LEFT)
    for c in row.cells: shade(c, bg)
cant_split_header(t3)
caption(doc,
    "Table 3. Source-specific pair-level overlap for all 10 drug pairs. All 10 pairs share 6 operational "
    "nodes and 3 KE-like labels (reported separately), distinct from these source-level counts. "
    "No composite sum score is computed across databases.")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5 — Psychiatric Context, Clinical Trials & Pharmacogenomics
#   + Figure 6 + Figure 7 + Figure 8 + summary
# ══════════════════════════════════════════════════════════════════════════════
sec_heading(doc, 5, "Psychiatric Context, Clinical Trials & Pharmacogenomics")

body(doc,
    "Three supplementary sources provide translational and pharmacogenomic context without serving as evidence "
    "of clinical efficacy or patient-level toxicity. The Comparative Toxicogenomics Database (CTD; snapshot "
    "2026-12-02) returned 0 Stage 1 core claims for the five focused drugs, but 276 association rows in the "
    "supplementary psychiatric table: 33 rows with a direct-evidence-text field present and 243 rows with an "
    "inference-gene field present. These are reported as separate field-presence counts, not as mutually "
    "exclusive categories summing to 276.")

body(doc,
    "ClinicalTrials.gov API v2 (re-queried 2026-12-18) yielded 583 query-result rows, corresponding to "
    "566 unique valid NCT IDs (566/566 status lookup OK) and 568 drug–NCT pairs, with 15 repeated additional "
    "rows. The 566 unique NCTs span 10 overallStatus categories.")

# Figure 6 (ar=2.18, very wide): standalone, width 90% (5.85in), height ≈2.68in
f6 = os.path.join(FIG_DIR, "fig_psychiatric_trials_revised.png")
standalone(doc, f6, width_frac=0.90)
caption(doc,
    "Figure 6. CTD field presence (direct-evidence-text vs inference-gene) and drug-level clinical trial "
    "registration counts.")

# Figure 7 (ar=1.67): standalone, height 3.2in
f7 = os.path.join(FIG_DIR, "fig_clinicaltrials_status_revised.png")
standalone(doc, f7, max_h=3.2)
caption(doc,
    "Figure 7. Distribution of 10 overallStatus categories across 566 unique NCT IDs "
    "(ClinicalTrials.gov API v2, re-queried 2026-12-18).")

# Figure 8 (ar=1.80, ClinPGx): standalone, width 65% (4.225in), height ≈2.35in
f8 = os.path.join(FIG_DIR, "fig_clinpgx_revised.png")
standalone(doc, f8, width_frac=0.65)
caption(doc,
    "Figure 8. ClinPGx annotation-bearing (7) vs queried-scope no-match (4) records. "
    "PCP chemical object PA128406980 (CID 6468): 0 clinical and 0 guideline annotations in the queried scope.")

# Status breakdown table (inline, compact)
body(doc,
    "The 10 overallStatus categories across 566 unique NCT IDs are: "
    "COMPLETED 312, UNKNOWN 74, RECRUITING 63, TERMINATED 42, WITHDRAWN 30, "
    "NOT_YET_RECRUITING 22, ACTIVE_NOT_RECRUITING 14, ENROLLING_BY_INVITATION 6, "
    "SUSPENDED 2, and APPROVED_FOR_MARKETING 1. These counts represent research activity context only.")

body(doc,
    "ClinPGx REST returned 11 records (7 annotation-bearing, 4 no-match within the queried scope). "
    "Re-query confirmed PCP chemical object PA128406980 (CID 6468), but with 0 clinical annotations and "
    "0 guideline annotations in the queried scope — reported as a scope-specific finding, not generalized "
    "as PCP being absent from ClinPGx globally.")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6 — Analytical Exceptions + Table 4
# ══════════════════════════════════════════════════════════════════════════════
sec_heading(doc, 6, "Analytical Exceptions, Data Gaps & Methodological Guardrails")

body(doc,
    "Four principal exceptions govern the interpretive boundaries of this report. First, 33 INCB source rows "
    "with missing or unmapped CIDs were retained in the source inventory for auditability but excluded from "
    "all identity-dependent joins and API queries; no CID imputation was performed. Second, BindingDB results "
    "are reported in two strictly separated tracks: the revised REST re-query (23 HTTP 200 responses; 33 "
    "affinity subrecords; 0/33 target accession; 0/33 assay context) and the legacy cache (323 response "
    "envelopes / 33 affinity subrecords). These are never merged, and the revised results do not support "
    "validated direct-target claims.")

body(doc,
    "Third, AOP-Wiki tier sensitivity produced a 4/4 AOPs (all-evidence) vs 0/4 AOPs (High-only) contrast "
    "for AO 341 reachability; this is interpreted as structural sensitivity to the evidence-tier filter, not "
    "as causal sufficiency or biological pathway absence. Fourth, database overlaps are non-additive: STRING "
    "and iLINCS counts are not summed into a composite score, and no Bliss excess, synergy, antagonism, or "
    "missing affinity/concentration units are computed or claimed.")

# Table 4 (5 rows: header + 4 exceptions, 3 cols)
T4 = [
    ("1",
     "33 missing/unmapped INCB CIDs — 33 rows retained in source inventory (373 total); excluded from all "
     "identity-dependent joins and API queries; no CID imputation performed.",
     "Prevents hallucinated mappings; 340 nonblank-CID rows (321 unique CIDs) form the verified query base."),
    ("2",
     "BindingDB legacy cache (323 envelopes / 33 subrecords) vs revised REST re-query (23 HTTP 200 responses; "
     "33 affinity subrecords; 0/33 target accession; 0/33 assay context) — two tracks never merged; "
     "revised results excluded from validated direct-target claims.",
     "Avoids overstating affinity evidence; 0/33 context confirmed prevents false direct-target claims."),
    ("3",
     "AOP tier sensitivity: AO 341 reachability 4/4 AOPs (all-evidence) → 0/4 AOPs (High-only) — framed as "
     "tier-filtering structural sensitivity; AOP 12/13 (antagonist) and AOP 48 (overactivation) directions "
     "kept distinct.",
     "Does not imply biological absence of pathway or causal sufficiency; reachability contrast reflects the "
     "evidence-tier filter, not the biology."),
    ("4",
     "Non-additive DB overlaps & unmeasured synergy/direction — STRING (functional association, "
     "required_score=700) ≠ direct binding; iLINCS (LIB_5 perturbation signatures) ≠ signed synergy/"
     "antagonism; no Bliss excess, no concentration units, no synergy claims.",
     "High-overlap pairs remain hypothesis-generating; synergy requires signed expression data and "
     "combination concentration–response experiments."),
]
t4 = doc.add_table(rows=5, cols=3)
t4.alignment = WD_TABLE_ALIGNMENT.CENTER
borders(t4); tight_margins(t4)
col_widths(t4, [0.45, 2.45, 3.60])
for j, h in enumerate(["#", "Issue / Gap / Handling", "Interpretive Impact"]):
    cell(t4.rows[0].cells[j], h, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, color=WHITE)
    shade(t4.rows[0].cells[j], HDRBG)
for i, (num, gap, impact) in enumerate(T4):
    row = t4.rows[i+1]; bg = LIGHTBG if i%2==0 else "FFFFFF"
    cell(row.cells[0], num, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    cell(row.cells[1], gap, align=WD_ALIGN_PARAGRAPH.LEFT)
    cell(row.cells[2], impact, align=WD_ALIGN_PARAGRAPH.LEFT)
    for c in row.cells: shade(c, bg)
cant_split_header(t4)
caption(doc,
    "Table 4. Key analytical exceptions, observed gaps, handling decisions, and interpretive impact.")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 7 — Reproducibility & Official References + Table 5
# ══════════════════════════════════════════════════════════════════════════════
sec_heading(doc, 7, "Reproducibility & Official References")

body(doc,
    "All database and API sources used in this study are publicly accessible. Where a DB release or API "
    "snapshot version was not archived at the time of query, the entry is explicitly marked 'Not pinned' — "
    "no version numbers have been invented. Official documentation URLs are provided below for reproducibility.")

# Table 5 (12 rows: header + 11 sources, 3 cols)
T5 = [
    ("INCB (International Narcotics Control Board)", "Not pinned",
     "https://www.incb.org"),
    ("PubChem PUG REST", "Not pinned",
     "https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest"),
    ("ChEMBL", "Not pinned", "https://www.ebi.ac.uk/chembl/"),
    ("BindingDB", "Not pinned", "https://www.bindingdb.org/"),
    ("STRING (protein functional association)", "Not pinned",
     "https://string-db.org/"),
    ("iLINCS / LINCS L1000 (LIB_5)", "Not pinned", "https://www.ilincs.org/"),
    ("AOP-Wiki", "Not pinned", "https://aop-wiki.org/"),
    ("CTD (Comparative Toxicogenomics Database)", "Snapshot 2026-12-02",
     "https://ctdbase.org/"),
    ("ClinicalTrials.gov API v2", "Re-queried 2026-12-18",
     "https://clinicaltrials.gov/api/v2/"),
    ("ClinPGx REST", "Not pinned", "https://clinpgx.org/"),
    ("UniProt REST", "Not pinned", "https://rest.uniprot.org/"),
]
t5 = doc.add_table(rows=len(T5)+1, cols=3)
t5.alignment = WD_TABLE_ALIGNMENT.CENTER
borders(t5); tight_margins(t5)
col_widths(t5, [2.10, 1.40, 3.00])
for j, h in enumerate(["Database / API", "Access or Snapshot Date", "Official URL"]):
    cell(t5.rows[0].cells[j], h, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, color=WHITE)
    shade(t5.rows[0].cells[j], HDRBG)
for i, (name, date, url) in enumerate(T5):
    row = t5.rows[i+1]; bg = LIGHTBG if i%2==0 else "FFFFFF"
    cell(row.cells[0], name, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    cell(row.cells[1], date, align=WD_ALIGN_PARAGRAPH.CENTER)
    cell(row.cells[2], url, align=WD_ALIGN_PARAGRAPH.LEFT)
    for c in row.cells: shade(c, bg)
cant_split_header(t5)
caption(doc,
    "Table 5. Public sources and official API documentation URLs. 'Not pinned' indicates that the DB release "
    "or API snapshot version was not archived at query time; no version numbers have been fabricated.")

# ── Save ──
doc.save(OUT)
print(f"Saved: {OUT}")
print(f"Size: {os.path.getsize(OUT):,} bytes")
