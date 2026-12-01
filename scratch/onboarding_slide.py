"""One-slide overview of the writer onboarding plan (docs/writer-onboarding.md)."""
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

OUT = sys.argv[1]

INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x5B, 0x65, 0x73)
ACCENT = RGBColor(0x1D, 0x4E, 0xD8)
ACCENT_SOFT = RGBColor(0xE8, 0xEE, 0xFB)
CARD = RGBColor(0xF5, 0xF6, 0xF8)
LINE = RGBColor(0xD5, 0xD9, 0xE0)
WARN_SOFT = RGBColor(0xFF, 0xF4, 0xE0)
WARN = RGBColor(0xB4, 0x5A, 0x09)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])


def box(x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(0.75)
    s.shadow.inherit = False
    return s


def text(shape_or_xywh, runs, size=12, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, margin=0.08):
    """runs: list of paragraphs; each paragraph is a str or list of (text, bold, color)."""
    if isinstance(shape_or_xywh, tuple):
        x, y, w, h = shape_or_xywh
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    else:
        shape = shape_or_xywh
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", Inches(margin))
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(3)
        parts = [(para, bold, color)] if isinstance(para, str) else para
        for t, b, c in parts:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(size)
            r.font.bold = b
            r.font.color.rgb = c
            r.font.name = "Segoe UI"
    return shape


# Title
text((0.5, 0.3, 12.3, 0.6), ["Writer onboarding: from Flare to Markdown, with AI"],
     size=26, bold=True)
text((0.5, 0.88, 12.3, 0.4),
     ["TIBCO and ibi writers move from MadCap Flare to Markdown in GitHub. "
      "We rehearse every step first, then train, then support."],
     size=13, color=MUTED)

# Timeline
steps = [
    ("1  Rehearse", "Right after go-live",
     "We run every step ourselves as a writer would, fix what breaks, correct the handbook"),
    ("2  Train", "Early December",
     "Four sessions, recorded, plus a written handbook"),
    ("3  Support", "Weeks 1–3",
     "First real changes reviewed with each writer; office hours twice a week"),
    ("4  Sign off", "End of support",
     "Each writer has published one real change on their own"),
]
x0, y0, w, h, gap = 0.5, 1.5, 2.95, 1.35, 0.17
for i, (title, when, body) in enumerate(steps):
    x = x0 + i * (w + gap)
    b = box(x, y0, w, h, fill=ACCENT if i == 0 else ACCENT_SOFT,
            shape=MSO_SHAPE.CHEVRON if False else MSO_SHAPE.RECTANGLE)
    fg = WHITE if i == 0 else INK
    text(b, [[(title, True, fg)], [(when, True, WHITE if i == 0 else ACCENT)],
             [(body, False, fg)]], size=11, margin=0.12)
    if i < len(steps) - 1:
        a = box(x + w + 0.01, y0 + h / 2 - 0.1, gap - 0.02, 0.2, fill=LINE,
                shape=MSO_SHAPE.RIGHT_ARROW)

# Three columns
cols = [
    ("Training sessions", [
        [("Flare to Markdown", True, INK), (" · 90 min · first edit in a practice repo", False, INK)],
        [("Branches and publishing", True, INK), (" · 90 min · staging, live, what not to break", False, INK)],
        [("Working with AI", True, INK), (" · 60 min · Copilot and Claude Code", False, INK)],
        [("Starting a new release", True, INK), (" · 45 min · optional", False, INK)],
        [("Spotfire writers: shorter track, own sites, no staging step", False, MUTED)],
    ]),
    ("How a change goes live", [
        [("Start every piece of work from the ", False, INK), ("live", True, INK), (" branch", False, INK)],
        [("Show it on ", False, INK), ("staging", True, INK), (" for review, including engineering previews of unreleased versions", False, INK)],
        [("Publish it to ", False, INK), ("live", True, INK), (" on its own, so one product can go live while another is still in review", False, INK)],
        [("Every change needs an approval; reviewers are assigned by product team", False, INK)],
    ]),
    ("AI, used safely", [
        [("Copilot or Claude Code, both company-approved, with Jira and GitHub connected", False, INK)],
        [("Best uses: one fix across many versions, new release set-up, release notes from Jira", False, INK)],
        [("Same rules file for both tools; Copilot reviews every change sent to staging", False, INK)],
        [("Writers read every change before saving it; AI never publishes", False, INK)],
    ]),
]
cy, cw, ch, cgap = 3.1, 3.98, 2.9, 0.18
for i, (head, lines) in enumerate(cols):
    x = 0.5 + i * (cw + cgap)
    box(x, cy, cw, ch, fill=CARD)
    box(x, cy, cw, 0.06, fill=ACCENT)
    text((x + 0.05, cy + 0.12, cw - 0.1, 0.4), [head], size=14, bold=True)
    bullets = [[("•  ", True, ACCENT)] + l for l in lines]
    text((x + 0.05, cy + 0.55, cw - 0.1, ch - 0.6), bullets, size=11)

# Decisions bar
b = box(0.5, 6.2, 12.33, 0.95, fill=WARN_SOFT)
text(b, [
    [("Decisions needed  ", True, WARN),
     ("Writers for the rehearsal and a writer-level test account  ·  "
      "Product teams and leads for reviewer assignment  ·  "
      "Automated page check ready for December?  ·  "
      "What replaces Flare snippets and variables  ·  "
      "Digital Platform: does changing the default branch affect builds?", False, INK)],
], size=11, anchor=MSO_ANCHOR.MIDDLE, margin=0.15)

prs.save(OUT)
print(OUT)
