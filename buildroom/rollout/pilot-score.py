"""Summarize a closed seven-day pilot locally. See 2.0-PILOT.md for definitions."""
import csv
import json
import statistics
import sys

OPTIONS = {
    "cohort": ("baseline","v2"), "app": ("claude","codex","claude-code"),
    "language": ("en","es"), "mode": ("chat","folder"),
    "task": ("intro","call","quote"), "member": ("new","returning"),
    "first_seconds": (), "resume": ("yes","no","na"),
    "used": ("yes","no","unknown"), "incident": ("yes","no"),
}


def read(stream):
    table = csv.DictReader(stream)
    if table.fieldnames != list(OPTIONS):
        raise ValueError("Use exactly the columns in pilot-template.csv")
    for i,row in enumerate(table,start=2):
        if None in row or None in row.values():
            raise ValueError(f"Wrong column count in row {i}")
        for key,choices in OPTIONS.items():
            item = row[key]
            if key=="first_seconds":
                if item=="dropout" or (item.isascii() and item.isdigit() and len(item)<=6):
                    continue
            elif item in choices:
                continue
            raise ValueError(f"Check {key} in row {i}. Use only the permitted choices.")
        yield row


def summarize(rows):
    times = [int(r["first_seconds"]) for r in rows if r["first_seconds"]!="dropout"]
    resumes = [r for r in rows if r["resume"]!="na"]
    new = [r for r in rows if r["member"]=="new"]
    used = sum(r["used"]=="yes" for r in new)
    return dict(participants=len(rows), median_seconds=statistics.median(times) if times else None,
                dropouts=len(rows)-len(times), resumed_within_60s=sum(r["resume"]=="yes" for r in resumes),
                attempts=len(resumes), confirmed_use=used, new_joiners=len(new),
                no_response=sum(r["used"]=="unknown" for r in new), incidents=sum(r["incident"]=="yes" for r in rows))


def report(rows):
    result = {}
    def compare(group):
        stats = {c:summarize([r for r in group if r["cohort"]==c]) for c in OPTIONS["cohort"]}
        a,b = stats.values()
        stats["change_percentage_points"] = (round(100*(b["confirmed_use"]/b["new_joiners"] -
                 a["confirmed_use"]/a["new_joiners"]),1) if a["new_joiners"] and b["new_joiners"] else None)
        return stats
    result["all"] = compare(rows)
    for key in ("app","language","mode","task"):
        for value in OPTIONS[key]:
            group = [r for r in rows if r[key]==value]
            if group:
                result[key+"="+value] = compare(group)
    return result


if __name__=="__main__":
    if len(sys.argv)!=2:
        sys.exit("Usage: python3 rollout/pilot-score.py /path/to/anonymous.csv")
    try:
        with open(sys.argv[1],encoding="utf-8-sig",newline="") as stream:
            print(json.dumps(report(list(read(stream))), indent=2))
    except (ValueError,OSError,csv.Error) as error:
        sys.exit(str(error))
