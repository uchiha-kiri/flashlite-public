"use strict";

const catalog = window.formationCatalog;
const byId = new Map(catalog.roster.map(ninja => [ninja.id, ninja]));
const $ = id => document.getElementById(id);
const grid = $("grid");
const slotButtons = [];
const positions = Array(9).fill("");
let selected = 0;
let talent = "";

function option(label, value) {
  return new Option(label, value);
}

function restore() {
  try {
    const saved = JSON.parse(localStorage.getItem("flashlite-formation-v1"));
    if (!saved || !Array.isArray(saved.positions)) return;
    const seen = new Set();
    let mains = 0;
    saved.positions.slice(0, positions.length).forEach((id, index) => {
      const ninja = byId.get(id);
      if (!ninja || seen.has(id) || seen.size === 4 || (ninja.main && mains)) return;
      if (ninja.main) mains += 1;
      seen.add(id);
      positions[index] = id;
    });
    talent = typeof saved.talent === "string" ? saved.talent : "";
  } catch (error) {
    // A restricted browser can still run the planner without local storage.
  }
}

function save() {
  try {
    localStorage.setItem("flashlite-formation-v1", JSON.stringify({positions, talent}));
  } catch (error) {}
}

function roster() {
  return positions.map((id, index) => ({ninja: byId.get(id), index}))
    .filter(row => row.ninja);
}

function canPlace(ninja) {
  if (positions.some((id, index) => id === ninja.id && index !== selected)) return false;
  if (!positions[selected] && roster().length === 4) return false;
  return !ninja.main || !roster().some(row => row.index !== selected && row.ninja.main);
}

function drawChoices() {
  const query = $("search").value.trim().toLowerCase();
  const matches = $("matches");
  matches.replaceChildren();
  const found = query ? catalog.roster.filter(ninja =>
    ninja.name.toLowerCase().includes(query) || ninja.id.includes(query)) : catalog.roster;
  for (const ninja of found.slice(0, 70)) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = ninja.name;
    button.disabled = !canPlace(ninja);
    const detail = document.createElement("small");
    detail.textContent = ninja.main ? "主角" : ninja.id;
    button.append(detail);
    button.addEventListener("click", () => {
      positions[selected] = ninja.id;
      if (roster().length < 4) {
        const next = positions.findIndex((id, index) => !id && index > selected);
        selected = next >= 0 ? next : positions.indexOf("");
      }
      draw();
    });
    matches.append(button);
  }
  if (!found.length) matches.textContent = "找不到匹配的忍者";
}

function skillLabel(skill) {
  return skill.kind + " · " + skill.name;
}

function drawSkills(team) {
  const details = $("skills");
  details.replaceChildren();
  for (const row of team) {
    for (const id of row.ninja.start.concat(row.ninja.main ? (talent ? [talent] : []) : row.ninja.chase)) {
      const skill = catalog.skills[id];
      const line = document.createElement("div");
      line.className = "skill";
      const name = document.createElement("strong");
      name.textContent = row.ninja.name + " · " + skillLabel(skill);
      const text = document.createElement("span");
      text.textContent = "　" + skill.description;
      line.append(name, text);
      details.append(line);
    }
  }
}

function drawChain() {
  const result = $("chain");
  const [position, id] = $("starter").value.split(":");
  const start = catalog.skills[id];
  result.replaceChildren();
  if (!start) {
    result.textContent = "上阵忍者后选择起手技能";
    return;
  }
  const states = $("state").value ? [$("state").value] : start.creates;
  appendStep(result, byId.get(positions[Number(position)]).name, start, states);
  const candidates = [];
  for (const row of roster()) {
    const choices = row.ninja.main ? (talent ? [talent] : []) : row.ninja.chase;
    for (const key of choices) {
      const skill = catalog.skills[key];
      if (skill.needs.length) candidates.push({ninja: row.ninja.name, skill, remaining: skill.limit});
    }
  }
  let active = states;
  for (let step = 0; active.length && step < 32; ++step) {
    const chase = candidates.find(candidate =>
      candidate.remaining > 0 && candidate.skill.needs.some(state => active.includes(state)));
    if (!chase) break;
    chase.remaining -= 1;
    active = chase.skill.creates;
    appendStep(result, chase.ninja, chase.skill, active);
  }
}

function appendStep(result, ninja, skill, states) {
  const line = document.createElement("li");
  line.textContent = ninja + " · " + skillLabel(skill);
  if (states.length) {
    const tag = document.createElement("small");
    tag.textContent = "造成 " + states.join("、");
    line.append(tag);
  }
  result.append(line);
}

function draw() {
  const team = roster();
  for (const [index, button] of slotButtons.entries()) {
    button.firstChild.textContent = byId.get(positions[index])?.name || "空位";
    button.setAttribute("aria-pressed", String(selected === index));
  }
  $("remove").disabled = !positions[selected];
  $("reset").disabled = !team.length;
  $("grid-help").textContent = "已选第 " + (selected + 1) + " 格 · " + team.length + "/4 人";
  drawChoices();

  const main = team.find(row => row.ninja.main);
  const talents = main ? main.ninja.chase : [];
  if (!talents.includes(talent)) talent = talents[0] || "";
  $("talent-row").hidden = !talents.length;
  $("talent").replaceChildren(...talents.map(id => option(catalog.skills[id].name, id)));
  $("talent").value = talent;

  const starter = $("starter");
  const old = starter.value;
  const options = team.flatMap(({ninja, index}) =>
    ninja.start.map(id => option(ninja.name + " · " + skillLabel(catalog.skills[id]), index + ":" + id)));
  starter.replaceChildren(...(options.length ? options : [option("尚未上阵", "")]));
  starter.disabled = !options.length;
  if (options.some(choice => choice.value === old)) starter.value = old;
  drawChain();
  drawSkills(team);
  save();
}

const version = catalog.version.match(/^NarutoBeta(.+)Build(\d+)$/);
$("version").textContent = version ? "国服 " + version[1] + " · Build " + version[2] : catalog.version;
for (let index = 0; index < positions.length; ++index) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "slot";
  const name = document.createElement("strong");
  const number = document.createElement("span");
  number.textContent = String(index + 1);
  button.append(name, number);
  button.addEventListener("click", () => {
    selected = index;
    draw();
  });
  slotButtons.push(button);
  grid.append(button);
}
$("search").addEventListener("input", drawChoices);
$("remove").addEventListener("click", () => { positions[selected] = ""; draw(); });
$("reset").addEventListener("click", () => { positions.fill(""); selected = 0; draw(); });
$("talent").addEventListener("change", () => {
  talent = $("talent").value;
  drawChain();
  drawSkills(roster());
  save();
});
$("starter").addEventListener("change", drawChain);
$("state").addEventListener("change", drawChain);
restore();
draw();
