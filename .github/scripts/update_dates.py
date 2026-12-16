import os, subprocess, sys, datetime
from zoneinfo import ZoneInfo

DATES = "docs/_data/dates.yml"
EXTS = (".pdf", ".png", ".jpg", ".jpeg")
SECTIONS = [
    ("docs/QSG/", "# QSGs"), ("docs/handbook/", "# Handbooks"), ("docs/apnote/", "# Application Notes"),
    ("docs/SDS/", "# SDS"), ("docs/brochures/", "# Brochures"), ("docs/images/logo/", "# Logos"),
    ("docs/images/products/", "# Product Images"), ("docs/distributor/", "# Distributor Support"),
    ("docs/PPWR/", "# EU PPWR"),
]

def fmt(d):
    return d.strftime("%b ") + str(d.day) + d.strftime(", %Y")

TODAY = fmt(datetime.datetime.now(ZoneInfo("Europe/London")).date())

def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout

def tracked(p):
    return any(p.startswith(f) for f, _ in SECTIONS) and p.lower().endswith(EXTS)

def changes(before, after):
    if not before or set(before) == {"0"}:
        before = after + "~1"
    added, removed = [], []
    for line in git("diff", "--name-status", "-M", before, after).splitlines():
        parts = line.split("\t")
        st = parts[0]
        if st.startswith("R"):
            removed.append(parts[1]); added.append(parts[2])
        elif st == "D":
            removed.append(parts[1])
        elif st in ("A", "M"):
            added.append(parts[1])
    return [p for p in added if tracked(p)], [p for p in removed if tracked(p)]

def entries(lines):
    return {l.strip()[len('- name: "'):-1]: i for i, l in enumerate(lines)
            if l.strip().startswith('- name: "')}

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

def remove(lines, name):
    i = entries(lines).get(name)
    if i is not None:
        del lines[i:i + 2]

def set_date(lines, path, date):
    name = os.path.basename(path)
    i = entries(lines).get(name)
    if i is not None:
        lines[i + 1] = f'  date: "{date}"'
        return
    heading = next((h for f, h in SECTIONS if path.startswith(f)), None)
    end = section_end(lines, heading) if heading else None
    entry = [f'- name: "{name}"', f'  date: "{date}"']
    if end is None:
        if heading:
            lines += ["", heading]
        lines += entry
    else:
        lines[end:end] = entry

def backfill(lines):
    files = [p for p in git("ls-files", "docs").splitlines() if tracked(p)]
    names = {os.path.basename(p) for p in files}
    for name in [n for n in entries(lines) if n not in names]:
        remove(lines, name)
    have = entries(lines)
    for p in sorted(files):
        if os.path.basename(p) not in have:
            day = git("log", "-1", "--format=%cs", "--", p).strip()
            set_date(lines, p, fmt(datetime.date.fromisoformat(day)))

if __name__ == "__main__":
    with open(DATES) as f:
        text = f.read()
    lines = [l.rstrip() for l in text.splitlines()]
    if sys.argv[1] == "--backfill":
        backfill(lines)
    else:
        added, removed = changes(sys.argv[1], sys.argv[2])
        for p in removed:
            remove(lines, os.path.basename(p))
        for p in added:
            set_date(lines, p, TODAY)
    new = "\n".join(lines) + "\n"
    if new != text:
        with open(DATES, "w") as f:
            f.write(new)
