
# 🌾 Stardew Valley Toolkit



[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-green.svg)](https://www.python.org/)

[![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B.svg)](https://streamlit.io/)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)



A web-based suite of tools for Stardew Valley players and modders. This application analyzes actual Stardew Valley game saves, models optimal sprinkler & scarecrow agricultural grids, and maps daily villager walking schedules using pathfinding algorithms.



Built entirely in **Python** using **Streamlit**, **XML Parsing**, **NumPy**, and **Breadth-First Search (BFS)**.



---



## 🚀 Quick Start (PowerShell / Windows)



Open **Alacritty** (or PowerShell) and run:



```powershell

git clone https://github.com/yazidkandi/Stardew-Toolkit.git

cd Stardew-Toolkit

python -m venv .venv

.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt

streamlit run app.py

```



---



## 🛠 Features Guide



### 1. Save-File Inspector & Parser



Extract game data directly from your local XML save file. If you don't have a save handy, use the built-in demo mode to preview features instantly.



![Save-File Inspector Interface](pRvwdAWB0R.jpg)



- **Total Earnings Tracking**: Reads cumulative historical gold.

- **Museum Artifact Auditor**: Cross-references donated pieces against the master catalog to identify missing Dwarf Scrolls, ancient seeds, and relics.

- **Friendship Matrix**: Displays average hearts, raw point totals, and rankings.

- **Unused Chest Locator**: Finds chests placed across your farm containing zero items to help declutter.

- **Data Export**: One-click download of your farm status as structured **JSON** or clean **Markdown**.



#### 📍 Where is my save file?

Press `Win + R`, paste this, and press Enter:

```text

%APPDATA%\StardewValley\Saves\

```

*Upload the file that looks like `FarmerName_123456789`.*



---



### 2. Sprinkler & Scarecrow Layout Optimizer



Maximize your plantable soil without leaving dry patches, wasting resources, or blocking paths.



![Layout Optimizer Grid Display](2d00d4901b6c.jpg)



- **Dynamic Grid Sizing**: Custom dimensions up to 25x25.

- **Multi-Tier Support**: Select Regular (4 tiles), Quality (8 tiles), or Iridium (24 tiles).

- **Scarecrow Coverage**: Automatically positions scarecrows to optimize coverage.

- **Walking Lane Generator**: Allocates central walking routes so you can navigate crops without trampling.

- **Real-Time Efficiency Analytics**: Displays total watered tiles, unwatered tiles, and material counts.



---



### 3. Villager Pathing & Daily Routine Visualizer



Explore Pelican Town's daily pedestrian dynamics using 2D tile-grid graph shortest pathing.



![Villager Pathing Visualizer](K_VBJqmeBvpgK5V7.jpg)



- **Schedule Modeling**: Track villagers like Abigail, Sebastian, and Leah between key landmarks across the day.

- **BFS Shortest-Path Calculation**: Computes the exact tile-by-tile journey between destinations.

- **Collision & Obstacle Avoidance**: Models buildings, walls, and rivers as impassable tiles (`🧱`).

- **Route Leg Inspection**: Step through daily schedules hour-by-hour to see where villagers are traveling.



---



*Made with ☕ and 🌾 for the Stardew Valley community.*

