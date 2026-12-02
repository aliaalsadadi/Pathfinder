"""One-off, style-preserving trim of Pathfinding_Report.docx to fit 6 pages.

Deletions/insertions only -- never rewrites styles:
  1. back up the docx
  2. remove the 5 code screenshots + their "Listing N" captions
     (the GitHub source-code link already present near the top is the replacement)
  3. delete sections 6.2 (50x50) and 6.3 (500x500) entirely
  4. shorten the section-6 intro so it describes only the 10x10 figure
  5. add the missing A* (Euclidean) panel to the 6.1 (10x10) figure

Run from the report/ directory with Word closed:  python trim_report.py
"""
import copy
import glob
import hashlib
import os
import shutil

import docx
from docx.shared import Emu
from docx.oxml.ns import qn

DOCX = "Pathfinding_Report.docx"
BACKUP = "Pathfinding_Report.pre6pp.docx"
EUCLID_IMG = os.path.normpath("../runs/astar_euclidean/maze_10_d30_0.png")
PANEL_CX, PANEL_CY = 2286000, 2384017  # EMU, matches the existing 6.1 panels


def sha1_file(path):
    with open(path, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()


def drawing_rids(el):
    """rIds of every embedded image under an lxml element."""
    return [b.get(qn("r:embed")) for b in el.findall(".//" + qn("a:blip"))
            if b.get(qn("r:embed"))]


def main():
    shutil.copyfile(DOCX, BACKUP)
    print("backup ->", BACKUP)

    doc = docx.Document(DOCX)
    part = doc.part
    body = doc.element.body

    # rId -> sha1 for every embedded image, and the set of code-screenshot rIds
    rid_sha = {rid: hashlib.sha1(rel.target_part.blob).hexdigest()
               for rid, rel in part.rels.items() if "image" in rel.reltype}
    code_hashes = {sha1_file(p) for p in glob.glob("code/*.png")}
    code_rids = {rid for rid, sha in rid_sha.items() if sha in code_hashes}

    children = list(body.iterchildren())

    def remove(el):
        el.getparent().remove(el)

    # ---- 1. remove code screenshots + following "Listing N" captions ----
    removed_code = 0
    for i, el in enumerate(children):
        if not el.tag.endswith("}p"):
            continue
        if set(drawing_rids(el)) & code_rids:
            # following caption paragraph
            nxt = children[i + 1] if i + 1 < len(children) else None
            if nxt is not None and nxt.tag.endswith("}p"):
                if docx.text.paragraph.Paragraph(nxt, doc).text.strip().startswith("Listing"):
                    remove(nxt)
            remove(el)
            removed_code += 1
    print("removed code screenshots:", removed_code)

    # ---- 2. delete sections 6.2 and 6.3 (everything from the 6.2 heading
    #         up to, but not including, the "7." conclusion heading) ----
    def para_text(el):
        return docx.text.paragraph.Paragraph(el, doc).text.strip()

    kids = list(body.iterchildren())
    start = end = None
    for i, el in enumerate(kids):
        if el.tag.endswith("}p"):
            t = para_text(el)
            if t.startswith("6.2") and start is None:
                start = i
            elif t.startswith("7.") and start is not None and end is None:
                end = i
                break
    assert start is not None and end is not None, "could not locate 6.2 / 7. boundaries"
    for el in kids[start:end]:
        remove(el)
    print("removed section 6.2/6.3 elements:", end - start)

    # ---- 3. shorten the section-6 intro paragraph ----
    new_intro = ("Every solution is rendered as an image using the colour scheme "
                 "shown in the legend below. Figure 5 shows the same 10x10 maze "
                 "solved by each algorithm; the small numbers are the A* f-values. "
                 "The visuals match the numbers: BFS explores a broad region, DFS "
                 "produces a long winding path, and A* reaches the same optimal path "
                 "while exploring a much smaller, goal-directed region.")
    for p in doc.paragraphs:
        if p.text.strip().startswith("Every solution is rendered"):
            runs = p.runs
            runs[0].text = new_intro
            for r in runs[1:]:
                r._r.getparent().remove(r._r)
            print("rewrote section-6 intro")
            break

    # ---- 4. add A* (Euclidean) panel to the 6.1 table ----
    kids = list(body.iterchildren())
    idx61 = next(i for i, el in enumerate(kids)
                 if el.tag.endswith("}p") and para_text(el).startswith("6.1"))
    tbl_el = next(el for el in kids[idx61 + 1:] if el.tag.endswith("}tbl"))
    table = docx.table.Table(tbl_el, doc)

    new_tr = copy.deepcopy(table.rows[0]._tr)   # clone a styled image row
    tbl_el.append(new_tr)
    new_row = table.rows[-1]

    def fill_cell(cell, img_path, caption):
        img_para = cap_para = None
        for p in cell.paragraphs:
            if p._p.findall(".//" + qn("w:drawing")):
                img_para = p
            elif p.text.strip():
                cap_para = p
        # swap image
        for r in list(img_para.runs):
            r._r.getparent().remove(r._r)
        img_para.add_run().add_picture(img_path, width=Emu(PANEL_CX), height=Emu(PANEL_CY))
        # set caption text (preserve the first run's styling)
        if cap_para is not None:
            cap_para.runs[0].text = caption
            for r in cap_para.runs[1:]:
                r._r.getparent().remove(r._r)

    def blank_cell(cell):
        for p in cell.paragraphs:
            for r in list(p.runs):
                r._r.getparent().remove(r._r)

    fill_cell(new_row.cells[0], EUCLID_IMG, "A* (Euclidean)")
    blank_cell(new_row.cells[1])
    print("added A* (Euclidean) panel to 6.1")

    doc.save(DOCX)
    print("saved", DOCX)


if __name__ == "__main__":
    main()
