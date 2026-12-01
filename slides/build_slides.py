"""Fill the instructor's 3-slide template with MIMIC's content.

Run from the project root:  .venv/bin/python slides/build_slides.py
"""
import copy
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Pt

TEMPLATE = os.path.expanduser("~/Downloads/ppt_Semester Project.pptx")
OUT = "MIMIC_Presentation.pptx"
LINK = "huggingface.co/spaces/VicegerentPrince/mimic"

prs = Presentation(TEMPLATE)
s1, s2, s3 = prs.slides


def shapes_by_name(slide):
    return {sh.name: sh for sh in slide.shapes}


def set_text(shape, *parts):
    """Replace a text box's text but keep its formatting.

    Each part goes into the matching run of the first paragraph; extra runs are blanked.
    """
    runs = shape.text_frame.paragraphs[0].runs
    for i, run in enumerate(runs):
        run.text = parts[i] if i < len(parts) else ""


def clone(shape, left, top, width=None):
    """Copy a shape on the same slide and move it."""
    el = copy.deepcopy(shape._element)
    shape._element.addprevious(el)
    new = [sh for sh in shape.part.slide.shapes if sh._element is el][0]
    new.left, new.top = Emu(left), Emu(top)
    if width is not None:
        new.width = Emu(width)
    return new


# Slide 1: title
sh = shapes_by_name(s1)
set_text(sh["TextBox 5"], "MIMIC")
sh["TextBox 6"].width = Emu(6_800_000)
set_text(sh["TextBox 6"], "A prompt-injection detector. It flags text that tries to hijack an AI model, "
                          "such as \"ignore your rules\" or hidden instructions.")
sh["TextBox 10"].width = Emu(3_400_000)
sh["TextBox 11"].width = Emu(3_400_000)
set_text(sh["TextBox 11"], "Muhammad Muneeb Shahzad")
for name in ("TextBox 12", "TextBox 13"):
    sh[name].left = Emu(4_000_000)
# registration number, styled like the instructor's name line but lighter
reg = clone(sh["TextBox 9"], 762_000, 6_270_000, 3_400_000)
set_text(reg, "FA24-BSE-085, Section A")
reg.text_frame.paragraphs[0].alignment = sh["TextBox 10"].text_frame.paragraphs[0].alignment

link = clone(sh["TextBox 6"], 762_000, 2_700_000, 7_000_000)
set_text(link, LINK)
run = link.text_frame.paragraphs[0].runs[0]
run.font.color.rgb = RGBColor(0x38, 0xBD, 0xF8)
run.font.size = Pt(14)

s1.shapes.add_picture("slides/octopus.png", Emu(8_150_000), Emu(1_250_000), height=Emu(3_950_000))

# Slide 2: technical specification
sh = shapes_by_name(s2)
set_text(sh["TextBox 16"], "MIMIC: Prompt-Injection Detector")
set_text(sh["TextBox 23"], "8 Public Datasets, Combined")
set_text(sh["TextBox 24"], "25,157 Prompts")
set_text(sh["TextBox 20"], "60% safe, 40% injection. Two extra test sets the models never saw: ",
         "662 prompts from another source", " and 2,240 disguised attacks.")
set_text(sh["TextBox 26"], "TF-IDF + Transformers")
set_text(sh["TextBox 27"], "Word 1–2 grams, MiniLM embeddings")
set_text(sh["TextBox 29"], "Train / Val / Test (80/10/10)")
set_text(sh["TextBox 30"], "Metrics: Accuracy, Precision, Recall, F1")

# Models evaluated: 8 chips in two rows instead of the template's 4
pill, chip = sh["Rounded Rectangle 9"], sh["TextBox 31"]
old = [sh[f"Rounded Rectangle {i}"] for i in (9, 10, 11, 12)] + [sh[f"TextBox {i}"] for i in (31, 32, 33, 34)]
rows = [["Logistic Regression", "Naive Bayes", "Linear SVM", "Random Forest"],
        ["k-NN", "Decision Tree", "MiniLM + LR", "DeBERTa-v3"]]
ROW_GAP, CHIP_GAP = 381_000, 114_300
for r, labels in enumerate(rows):
    x = pill.left
    for label in labels:
        w = 72_000 * len(label) + 340_000
        clone(pill, x, pill.top + r * ROW_GAP, w)
        set_text(clone(chip, x + 133_350, chip.top + r * ROW_GAP, w - 171_450), label)
        x += w + CHIP_GAP
for shape in old:
    shape._element.getparent().remove(shape._element)
card = sh["Rounded Rectangle 3"]
card.height = Emu(card.height + ROW_GAP)

# keep the left column vertically centred against the dark panel
shift = ROW_GAP // 2
for shape in s2.shapes:
    if shape.left < 6_900_000 and shape.top >= 2_309_812:
        shape.top = Emu(shape.top - shift)

# best result panel
panel = sh["Rounded Rectangle 1"]
set_text(sh["TextBox 17"], "TOP PERFORMING MODEL")
big = sh["TextBox 18"]
big.left, big.width = Emu(panel.left), Emu(panel.width)
big.text_frame.word_wrap = False
set_text(big, "0.985")
set_text(sh["TextBox 19"], "F1 Score on the test set")
badge, badge_text = sh["Rounded Rectangle 4"], sh["TextBox 22"]
badge.width = Emu(3_300_000)
badge.left = Emu(panel.left + (panel.width - badge.width) // 2)
badge_text.left, badge_text.width = badge.left, badge.width
set_text(badge_text, "DeBERTa-v3-small", " (fine-tuned, 3 epochs)")

extra = clone(sh["TextBox 19"], panel.left, 5_420_000, panel.width)
extra.height = Emu(560_000)
set_text(extra, "Unseen source: 0.73  ·  Disguised: 0.87")
p2 = copy.deepcopy(extra.text_frame.paragraphs[0]._p)
extra.text_frame._txBody.append(p2)
second = extra.text_frame.paragraphs[1]
second.runs[0].text = "Random Forest, best classical: 0.96 test, 0.45 unseen"
for p in extra.text_frame.paragraphs:
    for run in p.runs:
        run.font.bold = False
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

# Slide 3: course feedback (drafts for Muneeb to edit; must match the spoken script)
sh = shapes_by_name(s3)
learned = ["1. Turning raw text into features with TF-IDF and comparing classifiers.",
           "2. Fine-tuning a transformer (DeBERTa-v3) on a GPU for a real task.",
           "3. A high test score can hide weak results on data from a new source."]
strengths = ["1. Projects on real, unstructured data instead of toy examples.",
             "2. Freedom to use Hugging Face models alongside scikit-learn.",
             "3. Deploying the model made the project usable outside the notebook."]
suggestions = ["1. A guided lab on fine-tuning transformers on Colab or a GPU.",
               "2. More on testing models with unseen and adversarial data.",
               "3. A short session on deploying models to Hugging Face Spaces."]
for names, lines in [((13, 14, 15), learned), ((17, 18, 19), strengths), ((21, 22, 23), suggestions)]:
    for n, line in zip(names, lines):
        set_text(sh[f"TextBox {n}"], line)

prs.save(OUT)
print("saved", OUT)
