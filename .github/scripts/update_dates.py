import os, subprocess, sys, datetime
from zoneinfo import ZoneInfo

today = datetime.datetime.now(ZoneInfo("Europe/London")).date()
DATE = today.strftime("%b ") + str(today.day) + today.strftime(", %Y")
DATES = "docs/_data/dates.yml"
EXTS = (".pdf", ".png", ".jpg", ".jpeg")
SECTIONS = [
    ("/QSG/", "# QSGs"), ("/handbook/", "# Handbooks"), ("/apnote/", "# Application Notes"),
    ("/SDS/", "# SDS"), ("/brochures/", "# Brochures"), ("/images/logo/", "# Logos"),
    ("/images/products/", "# Product Images"),
]

def changes(before, after):
    if not before or set(before) == {"0"}:
        before = after + "~1"
    out = subprocess.run(["git", "diff", "--name-status", "-M", before, after],
                         capture_output=True, text=True, check=True).stdout
    added, removed = [], []
    for line in out.splitlines():
        parts = line.split("\t")
        st = parts[0]
        if st.startswith("R"):
            removed.append(parts[1]); added.append(parts[2])
        elif st == "D":
            removed.append(parts[1])
        elif st in ("A", "M"):
            added.append(parts[1])
    keep = lambda p: p.startswith("docs/") and p.lower().endswith(EXTS)
    return [p for p in added if keep(p)], [p for p in removed if keep(p)]

def find_entry(lines, name):
    for i, l in enumerate(lines):
        if l.strip() == f'- name: "{name}"':
            return i
    return None

def section_end(lines, heading):
    start = next((i for i, l in enumerate(lines) if l.strip() == heading), None)
    if start is None:
        return None
    end = start + 1
    for j in range(start + 1, len(lines)):
        s = lines[j].strip()
        if s.startswith("#"):
            break
        if s:
            end = j + 1
    return end

def update(text, added, removed):
    lines = text.splitlines()
    for path in removed:
        i = find_entry(lines, os.path.basename(path))
        if i is not None:
            del lines[i:i + 2]
    for path in added:
        name = os.path.basename(path)
        i = find_entry(lines, name)
        if i is not None:
            lines[i + 1] = f'  date: "{DATE}"'
            continue
        heading = next((h for frag, h in SECTIONS if frag in "/" + path), None)
        end = section_end(lines, heading) if heading else None
        entry = [f'- name: "{name}"', f'  date: "{DATE}"']
        if end is None:
            if heading:
                lines += ["", heading]
            lines += entry
        else:
            lines[end:end] = entry
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    added, removed = changes(sys.argv[1], sys.argv[2])
    if not added and not removed:
        sys.exit(0)
    with open(DATES) as f:
        text = f.read()
    new = update(text, added, removed)
    if new != text:
        with open(DATES, "w") as f:
            f.write(new)
