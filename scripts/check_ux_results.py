"""Validate reader-task evaluation records without inventing observations."""
import argparse
import json
from pathlib import Path

def evaluate(spec, report):
    if report.get("version") != spec["version"] or report.get("method") not in ("synthetic","expert","reader"):
        raise ValueError("invalid evaluation version or method")
    if type(report.get("width")) is not int or report["width"] not in (320,390,768,1280):
        raise ValueError("invalid viewport")
    tasks={t["id"]:t for t in spec["tasks"]}
    seen={}
    for row in report["results"]:
        if set(row)-{"id","status","actions","seconds"} or row["id"] not in tasks or row["id"] in seen:
            raise ValueError("invalid or duplicate task")
        if row["status"] not in ("pass","fail","not_run"):
            raise ValueError("invalid status")
        for key in ("actions","seconds"):
            if key in row and (type(row[key]) not in (int,float) or not 0 <= row[key] < float("inf")):
                raise ValueError("invalid observation")
        seen[row["id"]]=row["status"]
    missing=[k for k,t in tasks.items() if t["required"] and seen.get(k,"not_run")!="pass"]
    executed=sum(v!="not_run" for v in seen.values())
    passed=sum(v=="pass" for v in seen.values())
    return dict(method=report["method"],width=report["width"],executed=executed,passed=passed,success_rate=passed/executed if executed else None,blocked=missing)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    p.add_argument("--spec",type=Path,default=Path(__file__).resolve().parents[1]/"tests/ux-tasks.json")
    a=p.parse_args()
    result=evaluate(json.loads(a.spec.read_text()),json.loads(a.report.read_text()))
    print(json.dumps(result,ensure_ascii=False))
    raise SystemExit(bool(result["blocked"]))
