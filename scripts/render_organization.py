import argparse
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- BEGIN GENERATED ORGANIZATION -->"
END = "<!-- END GENERATED ORGANIZATION -->"

def render(groups, prefix):
    lines = [START, f"**{len(groups)}本部・{sum(len(d['skills']) for d in groups.values())}スキル**", "", "```mermaid", "flowchart TD", "    owner[発行責任者]"]
    for i, d in enumerate(groups.values()):
        lines.append(f'    owner --> d{i}["{d["label"]}（{len(d["skills"])}）"]')
    lines += ["```", ""]
    for d in groups.values():
        lines += [f'### {d["label"]}', ""]
        lines += [f"- [{n}]({prefix}{n}/SKILL.md)" for n in d["skills"]]
        lines += [""]
    return "\n".join(lines + [END])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    groups = yaml.safe_load((ROOT / "editorial/organization.yml").read_text())["divisions"]
    stale = []
    for name, prefix in [("README.md", ".claude/skills/"), (".claude/skills/README.md", "")]:
        path = ROOT / name
        old = path.read_text()
        if old.count(START) != 1 or old.count(END) != 1 or old.index(START) >= old.index(END):
            raise ValueError(f"invalid generated markers: {name}")
        new = old[:old.index(START)] + render(groups, prefix) + old[old.index(END)+len(END):]
        if new != old:
            stale.append(name)
            if not args.check:
                path.write_text(new)
    if args.check and stale:
        raise SystemExit("stale organization documentation: " + ", ".join(stale))

if __name__ == "__main__":
    main()
