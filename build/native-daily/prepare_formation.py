"""Build the offline formation catalog from a public game manifest and its archived XML."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zlib

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "assets/formation/catalog.js"
STATES = {"1": "小浮空", "2": "大浮空", "3": "倒地", "4": "击退"}


def field(row, name):
    return row.findtext(name) or ""


def references(row, key):
    return list(dict.fromkeys(node.text for node in row.findall(key)
                              if node.text and node.text.isascii() and node.text.isdigit()))


def prepare(manifest, archive):
    versions = json.loads(manifest.read_text(encoding="utf-8"))

    def rows(path):
        data = (archive / versions[path]["tag"] / path).read_bytes()
        return ET.fromstring(zlib.decompress(data))

    official_skills = {field(row, "id"): row for row in rows("config/skill/SkillCFG.xml")}
    loadouts = {field(row, "id"): row for row in rows("config/skill/NinjaSkillCFG.xml")}
    mains = {field(row, "ninjaId"): row for row in rows("config/skill/TalentSkillConfigCFG.xml")}
    roster, skills = [], {}

    def add_skill(key, kind):
        if key in skills:
            return
        row = official_skills[key]
        description = re.sub(r"<[^>]*>", "", field(row, "desc")).strip()
        state_codes = re.split(r"[,;]", field(row, "exStates"))
        creates = list(dict.fromkeys(STATES[code.strip()] for code in state_codes if code.strip() in STATES))
        trigger = re.search(r"追[打击]([^。，,]{0,40}?)(?:的敌人|敌人|的目标|目标|造成|[。，,])",
                            description)
        needs = [state for state in STATES.values() if trigger and state in trigger[1]]
        limit = re.search(r"每回合(?:至多|最多)?(?:可|能)?(?:触发|使用)\s*(\d+)\s*次", description)
        skills[key] = {
            "name": field(row, "name"),
            "description": description,
            "kind": kind,
            "creates": creates,
            "needs": needs,
            "limit": min(int(limit[1]), 8) if limit else 1,
        }

    for row in rows("config/user/NinjaInfoCFG.xml"):
        key = field(row, "id")
        name, title = field(row, "name"), field(row, "title")
        is_main = key in mains
        is_collectible = int(field(row, "risingStarTatter") or "0") > 0 or int(field(row, "aquireCardId") or "0") > 0
        if not is_main and (not name or key != field(row, "artisticId") or not is_collectible):
            continue
        roles = (("normalSkill", "普攻"), ("specialSkill", "奥义"), ("skill", "追打")) if is_main else (
            ("normals", "普攻"), ("specials", "奥义"), ("skills", "追打"))
        loadout = mains.get(key) if is_main else loadouts.get(key)
        if loadout is None:
            continue
        starters, chases = [], []
        for source, kind in roles:
            for skill_id in references(loadout, source):
                skill = official_skills.get(skill_id)
                if skill is None or (kind == "追打" and field(skill, "type") != "1"):
                    continue
                add_skill(skill_id, kind)
                (chases if kind == "追打" else starters).append(skill_id)
        if starters or chases:
            roster.append({"id": key, "name": (name + title).strip("[]") if not name else name + title,
                           "main": is_main, "start": starters, "chase": chases})

    if len(roster) < 300 or sum(row["main"] for row in roster) != 5:
        raise ValueError("Unexpected formation roster")
    catalog = {"version": versions["version"], "roster": roster, "skills": skills}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("window.formationCatalog = " +
                      json.dumps(catalog, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"{len(roster)} ninja entries, {len(skills)} skills, {catalog['version']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("archive", type=Path, help="Resource archive files directory")
    args = parser.parse_args()
    prepare(args.manifest, args.archive)
