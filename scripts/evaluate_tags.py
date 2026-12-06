"""Check a skill-tagging model's output against the job descriptions it read.

Usage: python3 evaluate_tags.py jds.csv skills.csv out_dir

Gold labels come from the description text itself (rule-based, then hand-checked):
  * required     = skills in "We need someone who knows ..." / "You must be comfortable with ..."
                   / "You will use ... every day" / "Required: ..."
  * nice-to-have = skills in "Nice to have: X" / "Bonus if you have used X" / "X is a plus, not a must"
Only skills on the official skill list can be gold. "Good communication matters" appears
in every JD as boilerplate and Communication is not on the list, so it is never gold.
"""
import csv, re, sys, json
from collections import Counter, defaultdict

jd_path, skills_path, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]

SKILLS = [r["skill"].strip() for r in csv.DictReader(open(skills_path)) if r["skill"].strip()]
SKILL_SET = set(SKILLS)

# Aliases accepted as the same skill: each maps to exactly ONE skill on the list.
ALIASES = {
    "Financial Modeling": "Financial Modelling",
    "Node": "Node.js",
    "JS": "JavaScript",
    "Excel": "Microsoft Excel",
    "Postgres": "PostgreSQL",
    "ML": "Machine Learning",
    "API": "REST APIs",
    "Social Media": "Social Media Marketing",
}

REQ_PATTERNS = [
    r"We need someone who knows (.+?)\.(?=\s|$)",
    r"You must be comfortable with (.+?)\.(?=\s|$)",
    r"You will use (.+?) every day\.(?=\s|$)",
    r"Required: (.+?)\.(?=\s|$)",
]
NICE_PATTERNS = [
    r"Nice to have: (.+?)\.(?=\s|$)",
    r"Bonus if you have used (.+?)\.(?=\s|$)",
    r"(?:^|\. )([A-Z][^.]*?) is a plus, not a must\.",
]


def split_list(s):
    parts = re.split(r",\s*|\s+and\s+", s)
    return [p.strip() for p in parts if p.strip()]


def extract(desc, patterns):
    found = []
    for p in patterns:
        for m in re.finditer(p, desc):
            found += split_list(m.group(1))
    return found


def is_soft(tag):
    return tag in {"Communication", "Teamwork", "Leadership", "Problem Solving", "Time Management"}


rows_out, problems = [], []
tot = Counter()
wrong_by_type = Counter()
wrong_tags = Counter()
noncanon_tags = Counter()

for r in csv.DictReader(open(jd_path)):
    jd, desc = r["jd_id"], r["description"]
    req = extract(desc, REQ_PATTERNS)
    nice = extract(desc, NICE_PATTERNS)
    for s in req + nice:
        if s not in SKILL_SET:
            problems.append(f"{jd}: extracted '{s}' not on skill list")
    req_set, nice_set = set(req), set(nice)
    gold = req_set | nice_set

    tags = [t.strip() for t in r["model_tags"].split(";") if t.strip()]
    correct, correct_noncanon, wrong, matched = [], [], [], set()
    for t in tags:
        canon = t if t in SKILL_SET else ALIASES.get(t)
        if canon and canon in gold:
            matched.add(canon)
            if canon == t:
                correct.append(t)
            else:
                correct_noncanon.append(f"{t} -> {canon}")
                noncanon_tags[t] += 1
        else:
            if is_soft(t):
                why = "soft skill (off list)"
            elif canon is None:
                why = "off list"
            else:
                why = "on list, not in JD"
            wrong.append(f"{t} [{why}]")
            wrong_by_type[why] += 1
            wrong_tags[t] += 1

    missed_req = sorted(req_set - matched)
    missed_nice = sorted(nice_set - matched)

    tot["jds"] += 1
    tot["tags"] += len(tags)
    tot["correct_exact"] += len(correct)
    tot["correct_alias"] += len(correct_noncanon)
    tot["wrong"] += len(wrong)
    tot["gold_req"] += len(req_set)
    tot["gold_nice"] += len(nice_set)
    tot["missed_req"] += len(missed_req)
    tot["missed_nice"] += len(missed_nice)
    tot["jds_all_right"] += int(not wrong and not missed_req and not missed_nice and not correct_noncanon)
    tot["jds_with_wrong"] += int(bool(wrong))
    tot["jds_with_missed_req"] += int(bool(missed_req))

    rows_out.append({
        "jd_id": jd, "title": r["title"], "company": r["company"],
        "gold_required": "; ".join(req), "gold_nice_to_have": "; ".join(nice),
        "model_tags": r["model_tags"],
        "right_exact": "; ".join(correct),
        "right_via_synonym": "; ".join(correct_noncanon),
        "wrong": "; ".join(wrong),
        "missed_required": "; ".join(missed_req),
        "missed_nice_to_have": "; ".join(missed_nice),
        "n_tags": len(tags), "n_right": len(correct) + len(correct_noncanon),
        "n_wrong": len(wrong), "n_missed_req": len(missed_req), "n_missed_nice": len(missed_nice),
    })

with open(f"{out_dir}/labels.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
    w.writeheader(); w.writerows(rows_out)

right = tot["correct_exact"] + tot["correct_alias"]
gold_all = tot["gold_req"] + tot["gold_nice"]
summary = {
    "counts": dict(tot),
    "precision_lenient": round(right / tot["tags"], 4),
    "precision_strict_exact_name": round(tot["correct_exact"] / tot["tags"], 4),
    "wrong_rate": round(tot["wrong"] / tot["tags"], 4),
    "miss_rate_required": round(tot["missed_req"] / tot["gold_req"], 4),
    "miss_rate_nice": round(tot["missed_nice"] / tot["gold_nice"], 4),
    "miss_rate_all": round((tot["missed_req"] + tot["missed_nice"]) / gold_all, 4),
    "wrong_by_type": dict(wrong_by_type),
    "wrong_tags": dict(wrong_tags.most_common()),
    "noncanonical_tags": dict(noncanon_tags.most_common()),
    "extraction_problems": problems,
}
json.dump(summary, open(f"{out_dir}/summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2))


# ---------- Extra views used in the write-up ----------
jd_rows = {r["jd_id"]: r for r in csv.DictReader(open(jd_path))}

# 1) Strict view: a matcher that compares exact strings with the skill list treats a
#    non-canonical tag (e.g. "Excel") as absent, so the skill is effectively missed.
strict_missed_req = 0
for r in rows_out:
    aliased = {x.split(" -> ")[1] for x in r["right_via_synonym"].split("; ") if x}
    req = set(s for s in r["gold_required"].split("; ") if s)
    strict_missed_req += len(set(s for s in r["missed_required"].split("; ") if s)) + len(aliased & req)

# 2) Misses by the phrase that introduced the required list.
PHRASES = ["We need someone who knows", "You must be comfortable with", "You will use", "Required:"]
by_phrase = {}
for r in rows_out:
    d = jd_rows[r["jd_id"]]["description"]
    p = next(k for k in PHRASES if k in d)
    req = [s for s in r["gold_required"].split("; ") if s]
    miss = [s for s in r["missed_required"].split("; ") if s]
    a = by_phrase.setdefault(p, [0, 0, 0]); a[0] += len(miss); a[1] += len(req); a[2] += 1

# 3) JDs where the nice-to-have was tagged but a required skill was dropped.
swap = [r["jd_id"] for r in rows_out if r["missed_required"]
        and r["gold_nice_to_have"] not in r["missed_nice_to_have"].split("; ")]

# 4) Simulate the proposed fix: a guard after the model that
#    (a) maps aliases to the canonical name, (b) drops tags not on the skill list,
#    (c) drops tags whose name/alias does not appear in the description text.
REV = defaultdict(set)
for a, c in ALIASES.items():
    REV[c].add(a)

def grounded(skill, desc):
    names = {skill} | REV[skill]
    return any(re.search(r"(?<![A-Za-z])" + re.escape(n) + r"(?![A-Za-z])", desc, re.I) for n in names)

fx = Counter()
for r in csv.DictReader(open(jd_path)):
    desc = r["description"]
    gold = set(extract(desc, REQ_PATTERNS)) | set(extract(desc, NICE_PATTERNS))
    req = set(extract(desc, REQ_PATTERNS))
    kept = set()
    for t in [t.strip() for t in r["model_tags"].split(";") if t.strip()]:
        c = t if t in SKILL_SET else ALIASES.get(t)
        if c is None or not grounded(c, desc):
            fx["dropped"] += 1
            fx["dropped_but_correct"] += int(c in gold) if c else 0
            continue
        kept.add(c)
    fx["kept"] += len(kept)
    fx["kept_correct"] += len(kept & gold)
    fx["missed_req"] += len(req - kept)

extra = {
    "strict_missed_required": strict_missed_req,
    "strict_miss_rate_required": round(strict_missed_req / tot["gold_req"], 4),
    "missed_required_by_phrase": {k: {"missed": v[0], "required": v[1], "jds": v[2],
                                      "rate": round(v[0] / v[1], 3)} for k, v in by_phrase.items()},
    "nice_tagged_but_required_dropped": swap,
    "fix_simulation": dict(fx) | {"precision_after": round(fx["kept_correct"] / fx["kept"], 4)},
}
summary.update(extra)
json.dump(summary, open(f"{out_dir}/summary.json", "w"), indent=2)
print(json.dumps(extra, indent=2))
