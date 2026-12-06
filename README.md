# Skill-tag accuracy check

How often are a model's skill tags right on 50 job descriptions? This repo holds the check, the per-JD labels, the code and a one-page write-up.

**Start with [`writeup.pdf`](writeup.pdf)**, which covers the check, the numbers, three failure patterns and the fix.

## Results (all 50 JDs, no sampling)

| Measure | Count | Rate |
|---|---|---|
| Tags right (154 exact name + 18 via synonym) | 172 of 200 | 86.0% |
| Tags right with exact skill-list name only | 154 of 200 | 77.0% |
| Tags wrong | 28 of 200 | 14.0% |
| Required skills missed | 25 of 177 | 14.1% |
| Required skills missed if matcher needs exact names | 43 of 177 | 24.3% |
| Nice-to-have skills missed | 30 of 50 | 60.0% |

## The check in brief

- **Gold skills** are skills on the provided list that the description names, either as required ("We need someone who knows", "You must be comfortable with", "You will use … every day", "Required:") or as nice-to-have ("Nice to have:", "Bonus if you have used", "… is a plus, not a must").
- **Right tag:** names a gold skill. A synonym counts only if it maps to exactly one listed skill, e.g. Excel → Microsoft Excel.
- **Wrong tag:** off the skill list, or on it but never named in the description.
- **Missed skill:** a gold skill with no tag. Required and nice-to-have misses are reported separately.
- "Good communication matters" appears in every JD as boilerplate. Communication is not on the list, so it is never gold.

The full rules and the alias table are in the `Rules` sheet of `results/labels.xlsx`.

## Files

| Path | What it is |
|---|---|
| `writeup.pdf` | One-page write-up |
| `results/labels.xlsx` | Per-JD labels (right / right via synonym / wrong / missed), a Summary sheet with live formulas, and a Rules sheet |
| `results/labels.csv` | Same labels as plain CSV |
| `results/summary.json` | Every number, including the simulation of the proposed fix |
| `scripts/evaluate_tags.py` | Produces all labels and numbers |
| `scripts/build_xlsx.py`, `scripts/build_pdf.py` | Build the workbook and the PDF from those results |
| `data/` | The two input files provided with the task (synthetic data) |

## Reproduce

```bash
mkdir -p out
python3 scripts/evaluate_tags.py data/job-descriptions-tagged.csv data/skill-list.csv out
```

This needs Python 3 only (standard library).

## Tool use

Claude (an AI assistant) wrote the scripts and drafted the write-up and label sheet. I reviewed every rule and failure pattern, and checked five rows by hand against their descriptions (JD010, JD025, JD034, JD043, JD047).
