import json
import xml.etree.ElementTree as ET
from collections import deque
from typing import Dict, List, Tuple, Set

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Stardew Toolkit", page_icon="🌾", layout="wide")

# ---------------------------------------------------------
# Demo XML Save (for instant testing without a local save)
# ---------------------------------------------------------
DEMO_XML = """<?xml version="1.0" encoding="utf-8"?>
<SaveGame>
  <player>
    <name>Yazid</name>
    <farmName>Bousseltane</farmName>
    <totalMoneyEarned>148250</totalMoneyEarned>
    <friendshipData>
      <item><key><string>Abigail</string></key><value><Friendship><Points>1250</Points></Friendship></value></item>
      <item><key><string>Sebastian</string></key><value><Friendship><Points>750</Points></Friendship></value></item>
      <item><key><string>Leah</string></key><value><Friendship><Points>1500</Points></Friendship></value></item>
      <item><key><string>Robin</string></key><value><Friendship><Points>1000</Points></Friendship></value></item>
    </friendshipData>
  </player>
  <locations>
    <GameLocation xsi:type="LibraryMuseum" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
      <museumPieces>
        <item><value><int>96</int></value></item>
        <item><value><int>97</int></value></item>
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
        <item>
          <key><Vector2><X>13</X><Y>14</Y></Vector2></key>
          <value><Object xsi:type="Chest" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
            <items><Item><name>Parsnip</name></Item></items>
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

def parse_save_xml(xml_bytes: bytes) -> Dict:
    root = ET.fromstring(xml_bytes)

    farmer_name = "Unknown"
    farm_name = "Unknown"
    total_earnings = 0
    friendships: Dict[str, int] = {}
    donated_ids: Set[int] = set()
    unused_chests: List[Dict] = []

    for elem in root.iter():
        tag = strip_ns(elem.tag)
        if tag == "player":
            for child in elem:
                ctag = strip_ns(child.tag)
                if ctag == "name" and child.text:
                    farmer_name = child.text
                elif ctag == "farmName" and child.text:
                    farm_name = child.text
                elif ctag == "totalMoneyEarned" and child.text:
                    total_earnings = int(child.text)
                elif ctag == "friendshipData":
                    for item in child:
                        npc, pts = None, 0
                        for sub in item.iter():
                            stag = strip_ns(sub.tag)
                            if stag == "string" and sub.text:
                                npc = sub.text
                            elif stag == "Points" and sub.text:
                                pts = int(sub.text)
                        if npc:
                            friendships[npc] = pts

        elif tag == "museumPieces":
            for sub in elem.iter():
                if strip_ns(sub.tag) in ("int", "string") and sub.text and sub.text.isdigit():
                    donated_ids.add(int(sub.text))

        elif tag == "item":
            # Check for chest objects with empty <items />
            val_elem = None
            key_elem = None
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

    missing_artifacts = [
        name for aid, name in MUSEUM_ARTIFACTS.items() if aid not in donated_ids
    ]
    avg_points = round(sum(friendships.values()) / len(friendships), 1) if friendships else 0.0
    avg_hearts = round(avg_points / 250, 2)

    return {
        "farmer": farmer_name,
        "farm": farm_name,
        "total_earnings": total_earnings,
        "donated_museum_count": len(donated_ids),
        "missing_museum_artifacts": missing_artifacts,
        "friendship_average_points": avg_points,
        "friendship_average_hearts": avg_hearts,
        "friendships": friendships,
        "unused_chests": unused_chests,
    }

def report_to_markdown(data: Dict) -> str:
    md = [
        f"# Stardew Valley Farm Report — {data['farm']} Farm",
        f"**Farmer:** {data['farmer']}",
        f"**Total Earnings:** {data['total_earnings']:,}g",
        f"**Friendship Average:** {data['friendship_average_hearts']} hearts ({data['friendship_average_points']} pts)",
        f"**Unused Chests Found:** {len(data['unused_chests'])}",
        "",
        "## Missing Museum Artifacts (Sample)",
    ]
    for art in data["missing_museum_artifacts"]:
        md.append(f"- {art}")
    if data["unused_chests"]:
        md.append("")
        md.append("## Unused Chest Coordinates")
        for c in data["unused_chests"]:
            md.append(f"- ({c['x']}, {c['y']})")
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
    grid = np.full((rows, cols), ".", dtype=object)  # . = empty, W = watered crop, S = sprinkler, C = scarecrow, P = path
    offsets = SPRINKLER_OFFSETS[sprinkler_type]
    radius = 2 if "Iridium" in sprinkler_type else 1

    # Walking lane down center & optional border
    if add_paths:
        mid_r = rows // 2
        for c in range(cols):
            grid[mid_r, c] = "P"

    # Place sprinklers greedily on a spaced lattice to maximize watered tiles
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
        # Place scarecrow near center (covers radius 8)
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
tabs = st.tabs(["📄 Save-File Inspector", "💧 Layout Optimizer", "🚶 Villager Pathing Visualizer"])

with tabs[0]:
    st.subheader("Save-File Parser & Farm Inspector")
    col_u1, col_u2 = st.columns([2, 1])
    with col_u1:
        uploaded = st.file_uploader("Upload Stardew Valley Save File (XML)", type=None)
    with col_u2:
        use_demo = st.checkbox("Use built-in demo save", value=(uploaded is None))

    raw_bytes = None
    if uploaded is not None and not use_demo:
        raw_bytes = uploaded.read()
    elif use_demo:
        raw_bytes = DEMO_XML.encode("utf-8")

    if raw_bytes:
        try:
            report = parse_save_xml(raw_bytes)
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Earnings", f"{report['total_earnings']:,}g")
            m2.metric("Avg Friendship", f"{report['friendship_average_hearts']} ❤")
            m3.metric("Missing Artifacts (Sample)", len(report["missing_museum_artifacts"]))
            m4.metric("Unused Chests", len(report["unused_chests"]))

            c_left, c_right = st.columns(2)
            with c_left:
                st.write("**Missing Museum Artifacts**")
                st.write(report["missing_museum_artifacts"])
            with c_right:
                st.write("**Friendships (Points)**")
                if report["friendships"]:
                    st.dataframe(pd.DataFrame(
                        [{"NPC": k, "Points": v, "Hearts": round(v / 250, 2)} for k, v in report["friendships"].items()]
                    ), use_container_width=True)

            md_text = report_to_markdown(report)
            json_text = json.dumps(report, indent=2)
            d1, d2 = st.columns(2)
            d1.download_button("⬇️ Download JSON Report", json_text, file_name="stardew_report.json", mime="application/json")
            d2.download_button("⬇️ Download Markdown Report", md_text, file_name="stardew_report.md", mime="text/markdown")
            with st.expander("Preview Markdown Report"):
                st.code(md_text, language="markdown")
        except Exception as e:
            st.error(f"Could not parse XML: {e}")

with tabs[1]:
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
    rendered = "\n".join("".join(emoji_map[cell] for cell in row) for row in grid)
    st.text(rendered)
    st.caption("Legend: 🌱 Watered Crop  |  💧 Sprinkler  |  🎃 Scarecrow  |  ⬜ Walking Lane  |  🟫 Unwatered")

with tabs[2]:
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

