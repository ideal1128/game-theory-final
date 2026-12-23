import re
import sys
import zipfile
import xml.etree.ElementTree as ET

ROOT = r"E:\ds_workplace\projects\game-theory-final"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
NS = {"w": W[1:-1], "a": A[1:-1]}

RESIDUES = [
    r"\\[A-Za-z]+",
    r"\\,", r"\\;", r"\\quad", r"\\left", r"\\right", r"\\Big", r"\\big",
    r"\$\$", r"\s\$|\$\s",
]
BAD = [
    "Game Theory Meets Large Language Models",
    "精确占优阈值",
    "精确阈值",
    "理论和实验分工均由本人在课程项目中完成",
    "20篇全文精读",
    "20 篇全文精读",
]


def text(path, part_filter):
    out = []
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if not part_filter(name):
                continue
            root = ET.fromstring(z.read(name))
            if name.startswith("word/"):
                chunks = [t.text or "" for t in root.iter(W + "t")]
                out.append((name, "".join(chunks)))
            else:
                chunks = [t.text or "" for t in root.iter(A + "t")]
                out.append((name, "".join(chunks)))
    return out


def scan(label, parts, out):
    total = 0
    for name, body in parts:
        total += len(body)
        for pat in RESIDUES:
            for m in re.finditer(pat, body):
                out.append(f"[RESIDUE] {label} {name} pat={pat} ctx={body[max(0,m.start()-35):m.end()+35]!r}")
        for bad in BAD:
            if bad in body:
                out.append(f"[BAD] {label} {name} contains {bad!r}")
        if "$" in body:
            out.append(f"[DOLLAR] {label} {name} has {body.count('$')} dollars")
        if "**" in body:
            out.append(f"[STAR] {label} {name} has raw ** markers")
    return total


def main():
    out = []
    docx = ROOT + r"\10-final-report.docx"
    pptx = ROOT + r"\11-final-defense.pptx"
    dp = text(docx, lambda n: n == "word/document.xml" or n.startswith("word/notesSlides/") or n.startswith("word/footnotes"))
    pp = text(pptx, lambda n: re.match(r"ppt/slides/slide\d+\.xml$", n) or re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", n))
    dt = scan("DOCX", dp, out)
    pt = scan("PPTX", pp, out)
    with zipfile.ZipFile(docx) as z:
        droot = ET.fromstring(z.read("word/document.xml"))
        n_tbl = sum(1 for _ in droot.iter(W + "tbl"))
        n_p = sum(1 for _ in droot.iter(W + "p"))
    out.append(f"DOCX parts={len(dp)} chars={dt} paragraphs={n_p} tables={n_tbl}")
    out.append(f"PPTX parts={len(pp)} chars={pt} slides={sum(1 for n,_ in pp if n.startswith('ppt/slides/'))} notes={sum(1 for n,_ in pp if n.startswith('ppt/notesSlides/'))}")
    out.append(f"docx_parts={[n for n,_ in dp]}")
    out.append(f"pptx_first3={[n for n,_ in pp[:3]]} last3={[n for n,_ in pp[-3:]]} total={len(pp)}")
    print("\n".join(out))
    print("EXIT=0")
    open(ROOT + r"\logs\check_final_text.log", "w", encoding="utf-8").write("\n".join(out) + "\nEXIT=0\n")


if __name__ == "__main__":
    main()
