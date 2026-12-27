import json
import os
import xml.etree.ElementTree as ET
from collections import deque
from typing import Dict, List, Tuple, Set

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Stardew Valley Toolkit", page_icon="🌾", layout="wide")

# ---------------------------------------------------------
# Demo XML Save (for instant testing without a local save)
# ---------------------------------------------------------
DEMO_XML = """<?xml version="1.0" encoding="utf-8"?>
<SaveGame>
  <currentSeason>spring</currentSeason>
  <dayOfMonth>18</dayOfMonth>
  <year>1</year>
  <player>
    <name>Yazid</name>
    <farmName>Bousseltane</farmName>
    <money>2450</money>
    <totalMoneyEarned>18250</totalMoneyEarned>
    <maxItems>12</maxItems>
    <houseUpgradeLevel>0</houseUpgradeLevel>
    <deepestMineLevel>18</deepestMineLevel>
    <farmingLevel>2</farmingLevel>
    <miningLevel>1</miningLevel>
    <foragingLevel>2</foragingLevel>
    <fishingLevel>0</fishingLevel>
    <combatLevel>1</combatLevel>
    <friendshipData>
      <item><key><string>Abigail</string></key><value><Friendship><Points>500</Points></Friendship></value></item>
      <item><key><string>Sebastian</string></key><value><Friendship><Points>250</Points></Friendship></value></item>
      <item><key><string>Leah</string></key><value><Friendship><Points>750</Points></Friendship></value></item>
      <item><key><string>Robin</string></key><value><Friendship><Points>250</Points></Friendship></value></item>
    </friendshipData>
  </player>
  <locations>
    <GameLocation xsi:type="LibraryMuseum" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
      <museumPieces>
        <item><value><int>96</int></value></item>
        <item><value><int>100</int></value></item>
      </museumPieces>
    </GameLocation>
    <GameLocation name="Farm">
      <objects>
        <item>
          <key><Vector2><X>12</X><Y>14</Y></Vector2></key>
          <value><Object xsi:type="Chest" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
            <items />
          </Object></value>
        </item>
      </objects>
    </GameLocation>
  </locations>
</SaveGame>
"""

MUSEUM_ARTIFACTS = {
    96: "Dwarf Scroll I", 97: "Dwarf Scroll II", 98: "Dwarf Scroll III",
    99: "Dwarf Scroll IV", 100: "Chipped Amphora", 101: "Arrowhead",
    103: "Ancient Doll", 104: "Elvish Jewelry", 105: "Chewing Stick",
    106: "Ornamental Fan", 107: "Dinosaur Egg", 108: "Rare Disc",
    109: "Ancient Sword", 110: "Rusty Spoon", 111: "Rusty Spur",
    112: "Rusty Cog", 113: "Chicken Statue", 114: "Ancient Seed",
}

def strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag

def safe_int(val, default: int = 0) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default

def parse_save_xml(xml_bytes: bytes) -> Dict:
    root = ET.fromstring(xml_bytes)

    season = "spring"
    day = 1
    year = 1
    farmer_name = "Unknown"
    farm_name = "Unknown"
    money = 0
    total_earnings = 0
    max_items = 12
    house_level = 0
    deepest_mine = 0
    skills = {"Farming": 0, "Mining": 0, "Foraging": 0, "Fishing": 0, "Combat": 0}
    friendships: Dict[str, int] = {}
    donated_ids: Set[int] = set()
    unused_chests: List[Dict] = []

    for child in root:
        tag = strip_ns(child.tag)
        if tag == "currentSeason" and child.text:
            season = child.text.lower()
        elif tag == "dayOfMonth" and child.text:
            day = safe_int(child.text, 1)
        elif tag == "year" and child.text:
            year = safe_int(child.text, 1)

    for elem in root.iter():
        tag = strip_ns(elem.tag)
        if tag == "player":
            for child in elem:
                ctag = strip_ns(child.tag)
                if ctag == "name" and child.text:
                    farmer_name = child.text
                elif ctag == "farmName" and child.text:
                    farm_name = child.text
                elif ctag == "money":
                    money = safe_int(child.text)
                elif ctag == "totalMoneyEarned":
                    total_earnings = safe_int(child.text)
                elif ctag == "maxItems":
                    max_items = safe_int(child.text, 12)
                elif ctag == "houseUpgradeLevel":
                    house_level = safe_int(child.text)
                elif ctag == "deepestMineLevel":
                    deepest_mine = safe_int(child.text)
                elif ctag == "farmingLevel":
                    skills["Farming"] = safe_int(child.text)
                elif ctag == "miningLevel":
                    skills["Mining"] = safe_int(child.text)
                elif ctag == "foragingLevel":
                    skills["Foraging"] = safe_int(child.text)
                elif ctag == "fishingLevel":
                    skills["Fishing"] = safe_int(child.text)
                elif ctag == "combatLevel":
                    skills["Combat"] = safe_int(child.text)
                elif ctag == "friendshipData":
                    for item in child:
                        npc, pts = None, 0
                        for sub in item.iter():
                            stag = strip_ns(sub.tag)
                            if stag == "string" and sub.text:
                                npc = sub.text
                            elif stag == "Points" and sub.text:
                                pts = safe_int(sub.text)
                        if npc:
                            friendships[npc] = pts

        elif tag == "museumPieces":
            for sub in elem.iter():
                if strip_ns(sub.tag) in ("int", "string") and sub.text and sub.text.isdigit():
                    donated_ids.add(int(sub.text))

        elif tag == "item":
            val_elem, key_elem = None, None
            for ch in elem:
                if strip_ns(ch.tag) == "value":
                    val_elem = ch
                elif strip_ns(ch.tag) == "key":
                    key_elem = ch
            if val_elem is not None:
                for obj in val_elem:
                    xsi_type = obj.attrib.get("{http://www.w3.org/2001/XMLSchema-instance}type", "")
                    if "Chest" in xsi_type:
                        items_node = None
                        for oc in obj:
                            if strip_ns(oc.tag) == "items":
                                items_node = oc
                        if items_node is not None and len(list(items_node)) == 0:
                            x, y = "?", "?"
                            if key_elem is not None:
                                for c in key_elem.iter():
                                    if strip_ns(c.tag) == "X" and c.text:
                                        x = c.text
                                    elif strip_ns(c.tag) == "Y" and c.text:
                                        y = c.text
                            unused_chests.append({"x": x, "y": y})

    missing_artifacts = [name for aid, name in MUSEUM_ARTIFACTS.items() if aid not in donated_ids]
    avg_points = round(sum(friendships.values()) / len(friendships), 1) if friendships else 0.0
    avg_hearts = round(avg_points / 250, 2)

    return {
        "farmer": farmer_name,
        "farm": farm_name,
        "season": season,
        "day": day,
        "year": year,
        "money": money,
        "total_earnings": total_earnings,
        "max_items": max_items,
        "house_level": house_level,
        "deepest_mine": deepest_mine,
        "skills": skills,
        "donated_museum_count": len(donated_ids),
        "missing_museum_artifacts": missing_artifacts,
        "friendship_average_points": avg_points,
        "friendship_average_hearts": avg_hearts,
        "friendships": friendships,
        "unused_chests": unused_chests,
    }

def build_new_player_todos(d: Dict) -> Dict[str, List[Dict]]:
    season = d["season"]
    day = d["day"]
    money = d["money"]
    days_left = max(0, 28 - day)
    skills = d["skills"]

    urgent = []
    upgrades = []
    skills_todo = []
    social = []

    # 1. Urgent / Seasonal
    if days_left <= 6 and season != "winter":
        urgent.append({
            "task": f"Stop planting slow crops — only {days_left} days left in {season.title()}!",
            "why": "Crops wither on Day 1 of the next season (except multi-season crops)."
        })
    elif season == "spring":
        urgent.append({
            "task": "Plant high-profit Spring crops (Strawberries at Egg Festival on Day 13, or Potatoes/Cauliflower).",
            "why": "Best early-game gold per day while you build capital."
        })
    elif season == "summer":
        urgent.append({
            "task": "Focus on Blueberries (multi-harvest) and Melons (Community Center & high value).",
            "why": "Summer is the strongest early gold-making season."
        })
    elif season == "fall":
        urgent.append({
            "task": "Plant Cranberries and Pumpkins before mid-season.",
            "why": "Huge cash flow before Winter shuts down outdoor farming."
        })
    else:
        urgent.append({
            "task": "Use Winter to push the Mines, upgrade tools, fish, and reorganize your farm.",
            "why": "Outdoor crops don't grow in Winter, so it's prime upgrade time."
        })

    if d["deepest_mine"] < 40:
        urgent.append({
            "task": f"Push deeper in the Mines (currently Floor {d['deepest_mine']} → aim for Floor 40).",
            "why": "Unlocks Iron Ore for Quality Sprinklers and faster tool upgrades."
        })
    elif d["deepest_mine"] < 80:
        urgent.append({
            "task": f"Reach Floor 80 in the Mines (currently Floor {d['deepest_mine']}).",
            "why": "Unlocks Gold Ore so you can craft Quality Sprinklers & stop watering by hand."
        })
    elif d["deepest_mine"] < 120:
        urgent.append({
            "task": f"Finish the Mines to Floor 120 (currently Floor {d['deepest_mine']}).",
            "why": "Gets you the Skull Key to unlock Skull Cavern."
        })

    if d["unused_chests"]:
        urgent.append({
            "task": f"Check or repurpose {len(d['unused_chests'])} empty chest(s) on your farm.",
            "why": "Organizing chests by category (Crops, Ore, Foraging, Tools) saves tons of time."
        })

    # 2. Upgrades & What to Buy
    if d["max_items"] <= 12:
        status = "You can afford this right now!" if money >= 2000 else f"Save {2000 - money:,}g more."
        upgrades.append({
            "task": "Buy the Large Pack (24 inventory slots) at Pierre's — 2,000g",
            "why": f"Biggest quality-of-life upgrade early on. {status}"
        })
    elif d["max_items"] <= 24:
        status = "You can afford this right now!" if money >= 10000 else f"Save {10000 - money:,}g more."
        upgrades.append({
            "task": "Save for the Deluxe Pack (36 inventory slots) at Pierre's — 10,000g",
            "why": f"Makes mining & foraging trips much smoother. {status}"
        })

    if d["house_level"] == 0:
        upgrades.append({
            "task": "Plan Farmhouse Upgrade 1 at Robin's — 10,000g + 450 Wood",
            "why": "Unlocks the Kitchen so you can cook food for energy & mining."
        })

    if money >= 2000:
        upgrades.append({
            "task": "Upgrade your Watering Can or Pickaxe at Clint's Blacksmith (Copper: 2,000g + 5 Copper Bars).",
            "why": "Upgraded Watering Can waters 3 tiles at once; Pickaxe breaks rocks faster."
        })

    if d["year"] == 1 and money >= 4000:
        upgrades.append({
            "task": "Build a Silo (100g, 100 Stone, 10 Clay, 5 Copper Bars) before a Coop/Barn.",
            "why": "Lets you scythe grass into free Hay for animals before buying a Coop (4,000g)."
        })

    # 3. Skills to Improve
    lowest_skills = sorted(skills.items(), key=lambda kv: kv[1])
    for sname, lvl in lowest_skills[:2]:
        if lvl < 5:
            tip_map = {
                "Fishing": "Buy the Training Rod at Willy's (25g) — makes the mini-game much easier until Level 5.",
                "Mining": "Visit the Mines on lucky days (check the TV Fortune Teller) for faster ladders and ore.",
                "Farming": "Harvest daily and focus on multi-harvest crops to reach Level 6 (Quality Sprinklers).",
                "Foraging": "Chop trees, shake bushes, and pick up seasonal items around town every few days.",
                "Combat": "Craft/buy a better weapon at the Adventurer's Guild once you unlock it.",
            }
            skills_todo.append({
                "task": f"Level up {sname} (currently Level {lvl})",
                "why": tip_map.get(sname, "Keep practicing to unlock better recipes and professions.")
            })

    # 4. Relationships & Museum
    if d["donated_museum_count"] < 15:
        social.append({
            "task": f"Donate artifacts & minerals to the Museum ({d['donated_museum_count']} donated so far).",
            "why": "Early rewards include free seeds, decorations, and the Rusty Key (at 60 donations)."
        })
    if d["friendship_average_hearts"] < 2:
        social.append({
            "task": "Pick 2–3 villagers and gift them twice a week (check birthdays on Pierre's calendar!).",
            "why": "Birthday gifts give 8× friendship points; higher hearts unlock recipes and mail gifts."
        })
    else:
        social.append({
            "task": "Keep talking to villagers and check Pierre's bulletin board for Help Wanted quests.",
            "why": "Easy gold + fast friendship boosts."
        })

    return {
        "🔥 Do Now / This Season": urgent,
        "🛒 Next Upgrades & What to Buy": upgrades,
        "📈 Skills to Focus On": skills_todo,
        "💬 Community, Museum & Villagers": social,
    }

def report_to_markdown(data: Dict, todos: Dict[str, List[Dict]]) -> str:
    md = [
        f"# Stardew Valley Action Plan — {data['farm']} Farm",
        f"**Farmer:** {data['farmer']} | **Date:** {data['season'].title()} {data['day']}, Year {data['year']}",
        f"**Current Gold:** {data['money']:,}g | **Total Earnings:** {data['total_earnings']:,}g",
        f"**Deepest Mine:** Floor {data['deepest_mine']} | **Avg Friendship:** {data['friendship_average_hearts']} hearts",
        "",
    ]
    for category, items in todos.items():
        md.append(f"## {category}")
        for it in items:
            md.append(f"- [ ] **{it['task']}** — {it['why']}")
        md.append("")
    return "\n".join(md)

# ---------------------------------------------------------
# Layout Optimizer Logic
# ---------------------------------------------------------
SPRINKLER_OFFSETS = {
    "Regular (4 tiles)": [(0, -1), (0, 1), (-1, 0), (1, 0)],
    "Quality (8 tiles)": [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if not (dx == 0 and dy == 0)],
    "Iridium (24 tiles)": [(dx, dy) for dx in range(-2, 3) for dy in range(-2, 3) if not (dx == 0 and dy == 0)],
}

def optimize_layout(rows: int, cols: int, sprinkler_type: str, add_scarecrow: bool, add_paths: bool):
    grid = np.full((rows, cols), ".", dtype=object)
    offsets = SPRINKLER_OFFSETS[sprinkler_type]
    radius = 2 if "Iridium" in sprinkler_type else 1

    if add_paths:
        mid_r = rows // 2
        for c in range(cols):
            grid[mid_r, c] = "P"

    step = radius * 2 + 1
    for r in range(radius, rows, step):
        for c in range(radius, cols, step):
            if grid[r, c] == "P":
                continue
            grid[r, c] = "S"
            for dx, dy in offsets:
                nr, nc = r + dy, c + dx
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr, nc] == ".":
                    grid[nr, nc] = "W"

    if add_scarecrow:
        cr, cc = rows // 2, cols // 2
        if grid[cr, cc] == "P" and cr + 1 < rows:
            cr += 1
        grid[cr, cc] = "C"

    stats = {
        "plantable_watered": int(np.sum(grid == "W")),
        "sprinklers": int(np.sum(grid == "S")),
        "scarecrows": int(np.sum(grid == "C")),
        "paths": int(np.sum(grid == "P")),
        "unwatered": int(np.sum(grid == ".")),
    }
    return grid, stats

# ---------------------------------------------------------
# Villager Pathing (BFS on Pelican Town Grid)
# ---------------------------------------------------------
TOWN_ROWS, TOWN_COLS = 10, 14
LANDMARKS = {
    "Farm Exit": (4, 0),
    "Robin's House": (1, 3),
    "Pierre's Store": (4, 6),
    "Town Square": (5, 7),
    "Saloon": (6, 9),
    "Museum": (7, 12),
    "Beach Entrance": (9, 7),
}
WALLS = {(2, 5), (2, 6), (2, 7), (3, 5), (7, 3), (7, 4), (8, 3)}
SCHEDULES = {
    "Abigail": [(6, "Pierre's Store"), (10, "Town Square"), (15, "Saloon"), (20, "Beach Entrance")],
    "Sebastian": [(10, "Robin's House"), (14, "Saloon"), (18, "Beach Entrance")],
    "Leah": [(9, "Town Square"), (13, "Saloon"), (17, "Museum")],
}

def bfs_path(start: Tuple[int, int], goal: Tuple[int, int]) -> List[Tuple[int, int]]:
    q = deque([(start, [start])])
    visited = {start}
    while q:
        (r, c), path = q.popleft()
        if (r, c) == goal:
            return path
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < TOWN_ROWS and 0 <= nc < TOWN_COLS and (nr, nc) not in WALLS and (nr, nc) not in visited:
                visited.add((nr, nc))
                q.append(((nr, nc), path + [(nr, nc)]))
    return [start]

# ---------------------------------------------------------
# UI
# ---------------------------------------------------------
st.title("🌾 Stardew Valley Toolkit")
st.caption("Import your save file to get a personalized new-player to-do list, optimize your farm layout, and preview villager routes.")

# Save loader at the top so it powers the whole dashboard immediately
with st.expander("📂 Load Your Save File", expanded=True):
    l1, l2 = st.columns([2, 1])
    with l1:
        uploaded = st.file_uploader("Upload Stardew Valley Save (extensionless or .xml)", type=None)
    with l2:
        use_demo = st.checkbox("Use built-in demo save", value=(uploaded is None))
    local_path = st.text_input(
        "Or paste full local save path (fast for large saves)",
        placeholder=r"C:\Users\y\AppData\Roaming\StardewValley\Saves\YourFarm_123456\YourFarm_123456",
    )

raw_bytes = None
if local_path and os.path.isfile(local_path.strip('"')):
    with open(local_path.strip('"'), "rb") as f:
        raw_bytes = f.read()
elif uploaded is not None and not use_demo:
    raw_bytes = uploaded.read()
elif use_demo:
    raw_bytes = DEMO_XML.encode("utf-8")

tabs = st.tabs([
    "✅ New-Player To-Do List",
    "📊 Farm Inspector & Export",
    "💧 Layout Optimizer",
    "🚶 Villager Pathing",
])

report = None
todos = None
if raw_bytes:
    try:
        report = parse_save_xml(raw_bytes)
        todos = build_new_player_todos(report)
    except Exception as e:
        st.error(f"Could not parse save file XML: {e}")

with tabs[0]:
    if not report:
        st.info("Load a save file (or check **Use built-in demo save**) above to generate your personalized to-do list.")
    else:
        st.subheader(f"{report['farm']} Farm — {report['season'].title()} {report['day']}, Year {report['year']}")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Current Gold", f"{report['money']:,}g")
        m2.metric("Deepest Mine", f"Floor {report['deepest_mine']}")
        m3.metric("Backpack Slots", f"{report['max_items']}")
        m4.metric("Avg Friendship", f"{report['friendship_average_hearts']} ❤")

        st.divider()
        for category, items in todos.items():
            st.markdown(f"### {category}")
            if not items:
                st.write("All caught up here!")
            for idx, item in enumerate(items):
                st.checkbox(f"**{item['task']}**  \n_{item['why']}_", key=f"todo_{category}_{idx}")

        md_text = report_to_markdown(report, todos)
        st.download_button("⬇️ Download To-Do List (.md)", md_text, file_name="stardew_todo.md", mime="text/markdown")

with tabs[1]:
    if not report:
        st.info("Load a save file above to inspect stats and export reports.")
    else:
        st.subheader("Farm Inspector & Reports")
        c1, c2 = st.columns(2)
        with c1:
            st.write("**Skill Levels**")
            st.dataframe(
                pd.DataFrame([{"Skill": k, "Level": v} for k, v in report["skills"].items()]),
                use_container_width=True,
                hide_index=True,
            )
            st.write("**Missing Museum Artifacts (Sample)**")
            st.write(report["missing_museum_artifacts"])
        with c2:
            st.write("**Friendships**")
            if report["friendships"]:
                st.dataframe(
                    pd.DataFrame([
                        {"NPC": k, "Points": v, "Hearts": round(v / 250, 2)}
                        for k, v in sorted(report["friendships"].items(), key=lambda x: -x[1])
                    ]),
                    use_container_width=True,
                    hide_index=True,
                )
            if report["unused_chests"]:
                st.write("**Empty Chests**")
                st.write(report["unused_chests"])

        json_text = json.dumps(report, indent=2)
        md_text = report_to_markdown(report, todos)
        d1, d2 = st.columns(2)
        d1.download_button("⬇️ Download JSON Report", json_text, file_name="stardew_report.json", mime="application/json")
        d2.download_button("⬇️ Download Markdown Report", md_text, file_name="stardew_report.md", mime="text/markdown")

with tabs[2]:
    st.subheader("Sprinkler & Scarecrow Layout Optimizer")
    o1, o2, o3, o4 = st.columns(4)
    rows = o1.slider("Rows", 7, 25, 13)
    cols = o2.slider("Columns", 7, 25, 15)
    sp_type = o3.selectbox("Sprinkler Tier", list(SPRINKLER_OFFSETS.keys()), index=2)
    add_sc = o4.checkbox("Include Scarecrow", value=True)
    add_paths = st.checkbox("Add center walking lane", value=True)

    grid, stats = optimize_layout(rows, cols, sp_type, add_sc, add_paths)
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Watered Plantable Tiles", stats["plantable_watered"])
    s2.metric("Sprinklers", stats["sprinklers"])
    s3.metric("Scarecrows", stats["scarecrows"])
    s4.metric("Path Tiles", stats["paths"])

    emoji_map = {".": "🟫", "W": "🌱", "S": "💧", "C": "🎃", "P": "⬜"}
    st.text("\n".join("".join(emoji_map[cell] for cell in row) for row in grid))
    st.caption("Legend: 🌱 Watered Crop  |  💧 Sprinkler  |  🎃 Scarecrow  |  ⬜ Walking Lane  |  🟫 Unwatered")

with tabs[3]:
    st.subheader("Villager Pathing & Daily Routine Visualizer")
    npc = st.selectbox("Select Villager", list(SCHEDULES.keys()))
    sched = SCHEDULES[npc]
    st.write("**Daily Schedule:** " + " → ".join(f"{hr}:00 {loc}" for hr, loc in sched))

    leg_idx = st.slider("Inspect Route Leg", 0, len(sched) - 2, 0)
    start_name, end_name = sched[leg_idx][1], sched[leg_idx + 1][1]
    path = bfs_path(LANDMARKS[start_name], LANDMARKS[end_name])

    tgrid = np.full((TOWN_ROWS, TOWN_COLS), "🟩", dtype=object)
    for wr, wc in WALLS:
        tgrid[wr, wc] = "🧱"
    for pr, pc in path:
        tgrid[pr, pc] = "🟨"
    for lname, (lr, lc) in LANDMARKS.items():
        if lname == start_name:
            tgrid[lr, lc] = "🔵"
        elif lname == end_name:
            tgrid[lr, lc] = "🔴"
        else:
            tgrid[lr, lc] = "🏠"

    st.write(f"**Route:** `{start_name}` (🔵) → `{end_name}` (🔴) — **{len(path)-1} tiles** (BFS shortest path)")
    st.text("\n".join("".join(row) for row in tgrid))
    st.caption("Legend: 🔵 Start  |  🔴 Destination  |  🟨 Path  |  🏠 Landmark  |  🧱 Obstacle  |  🟩 Walkable")
