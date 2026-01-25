import pygame
import networkx as nx
import random
import math
import numpy as np
import os
import json
import threading
from collections import deque, defaultdict

# Try importing requests for the AI API
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False
    print("Warning: 'requests' library not found. AI API calls will be simulated.")

# -----------------------------
# 1. CONFIGURATION & ASSETS
# -----------------------------
pygame.init()

# --- DYNAMIC RESOLUTION LOGIC ---
info = pygame.display.Info()
SCREEN_W = info.current_w
SCREEN_H = info.current_h

# Set window size to 90% of screen size to ensure it fits with decorations
WIDTH = int(SCREEN_W * 0.9)
HEIGHT = int(SCREEN_H * 0.9)

# Safety clamps
WIDTH = max(1024, min(1920, WIDTH))
HEIGHT = max(700, min(1200, HEIGHT))

# Dynamic Layout Ratios
MAP_WIDTH = int(WIDTH * 0.65)
UI_WIDTH = WIDTH - MAP_WIDTH

screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("AURAI – Transit Optimization Environment")

# LLM Configuration
LLM_CONFIG = {
    "model": "google/gemma-3-27b-it",
    "endpoint": "https://gemma-3-27b-3ca9s.paas.ai.telus.com/v1/completions",
    "token": "dc8704d41888afb2b889a8ebac81d12f"
}

# Simulation Defaults
FPS = 60
DEFAULT_CAPACITY = 150
COST_PER_VEHICLE = 100
TICKET_PRICE = 3.25

# Weights
W_WAIT = 0.4
W_CROWD = 0.4
W_SPEED = 0.2

# Colors
COL_BG = (15, 15, 20)
COL_PANEL = (25, 27, 35)
COL_ACCENT = (0, 160, 255)
COL_ACCENT_HOVER = (50, 190, 255)
COL_TEXT = (250, 250, 250)
COL_SUBTEXT = (160, 160, 170)
COL_GOOD = (46, 204, 113)
COL_BAD = (231, 76, 60)
COL_WARN = (241, 196, 15)
COL_NEUTRAL = (60, 62, 70)
COL_TAB_ACTIVE = (45, 47, 55)
COL_TAB_INACTIVE = (25, 27, 35)
COL_OVERLAY_BG = (10, 10, 15, 245)

# Fonts
font_title = pygame.font.SysFont("Arial", 28, bold=True)
font_header = pygame.font.SysFont("Arial", 20, bold=True)
font_ui = pygame.font.SysFont("Arial", 16)
font_bold = pygame.font.SysFont("Arial", 16, bold=True)
font_small = pygame.font.SysFont("Arial", 13)
font_mono = pygame.font.SysFont("Consolas", 12)

# -----------------------------
# 2. DATA STRUCTURES (GRAPH)
# -----------------------------
G = nx.Graph()

stations = [
    "Vaughan MC", "Hwy 407", "Pioneer Village", "York Univ", "Finch West", "Downsview", "Sheppard West", 
    "Wilson", "Yorkdale", "Lawrence West", "Glencairn", "Cedarvale", "St Clair W", "Dupont", "Spadina", 
    "St George", "Museum", "Queen's Park", "St Patrick", "Osgoode", "St Andrew", "Union", "King", "Queen", 
    "Dundas", "College", "Wellesley", "Bloor-Yonge", "Rosedale", "Summerhill", "St Clair", "Davisville", 
    "Eglinton", "Lawrence", "York Mills", "Sheppard-Yonge", "North York Ctr", "Finch",
    "Kipling", "Islington", "Royal York", "Old Mill", "Jane", "Runnymede", "High Park", "Keele", 
    "Dundas West", "Lansdowne", "Dufferin", "Ossington", "Christie", "Bathurst", "Spadina L2", "Bay", "Sherbourne", 
    "Castle Frank", "Broadview", "Chester", "Pape", "Donlands", "Greenwood", "Coxwell", "Woodbine", 
    "Main St", "Victoria Park", "Warden", "Kennedy", "Bayview", "Bessarion", "Leslie", "Don Mills",
    "Humber College", "Westmore", "Martin Grove", "Albion", "Stevenson", "Mount Olive", "Rowntree Mills", 
    "Pearldale", "Duncanwoods", "Milvan Rumike", "Emery", "Signet Arrow", "Norfinch Oakdale", 
    "Jane and Finch", "Driftwood", "Tobermory", "Sentinel"
]

G.add_nodes_from(stations)

pos = {
    # Line 1 (Yellow) - Left Side
    "Vaughan MC": (183, 53), "Hwy 407": (183, 75), "Pioneer Village": (205, 98), "York Univ": (227, 121),
    "Finch West": (249, 143), "Downsview": (270, 165), "Sheppard West": (292, 187), "Wilson": (292, 210),
    "Yorkdale": (292, 228), "Lawrence West": (292, 245), "Glencairn": (292, 263), "Cedarvale": (292, 281),
    "St Clair W": (326, 317), "Dupont": (344, 342), "Spadina": (344, 365), "St George": (367, 372),
    "Museum": (368, 404), "Queen's Park": (368, 435), "St Patrick": (368, 467), "Osgoode": (368, 498),
    "St Andrew": (368, 529), "Union": (391, 561),
    
    # Line 1 (Yellow) - Right Side
    "King": (414, 529), "Queen": (414, 498), "Dundas": (414, 466), "College": (414, 435),
    "Wellesley": (414, 403), "Bloor-Yonge": (414, 372), "Rosedale": (414, 351), "Summerhill": (414, 333),
    "St Clair": (414, 316), "Davisville": (414, 298), "Eglinton": (414, 281), "Lawrence": (414, 245),
    "York Mills": (414, 210), "Sheppard-Yonge": (414, 187), "North York Ctr": (414, 165), "Finch": (414, 142),
    
    # Line 2 (Green)
    "Kipling": (88, 372), "Islington": (105, 372), "Royal York": (124, 372), "Old Mill": (141, 372),
    "Jane": (159, 372), "Runnymede": (176, 372), "High Park": (194, 372), "Keele": (211, 372),
    "Dundas West": (229, 372), "Lansdowne": (247, 372), "Dufferin": (263, 372), "Ossington": (281, 372),
    "Christie": (299, 372), "Bathurst": (316, 372), "Spadina L2": (344, 372), "Bay": (391, 372), "Sherbourne": (442, 372),
    "Castle Frank": (459, 372), "Broadview": (476, 372), "Chester": (495, 372), "Pape": (512, 372),
    "Donlands": (529, 372), "Greenwood": (547, 372), "Coxwell": (565, 372), "Woodbine": (583, 372),
    "Main St": (600, 372), "Victoria Park": (629, 341), "Warden": (659, 311), "Kennedy": (688, 281),
    
    # Line 4 (Purple)
    "Bayview": (445, 187), "Bessarion": (476, 187), "Leslie": (507, 187), "Don Mills": (538, 187),

    # Line 6 (Finch West)
    "Humber College": (43, 159), "Westmore": (55, 143), "Martin Grove": (67, 143), "Albion": (79, 143),
    "Stevenson": (91, 143), "Mount Olive": (103, 143), "Rowntree Mills": (115, 143), "Pearldale": (126, 143),
    "Duncanwoods": (138, 143), "Milvan Rumike": (150, 143), "Emery": (161, 143), "Signet Arrow": (173, 143),
    "Norfinch Oakdale": (185, 143), "Jane and Finch": (197, 143), "Driftwood": (209, 143),
    "Tobermory": (221, 143), "Sentinel": (233, 143)
}

edges_raw = [
    ("Vaughan MC", "Hwy 407"), ("Hwy 407", "Pioneer Village"), ("Pioneer Village", "York Univ"),
    ("York Univ", "Finch West"), ("Finch West", "Downsview"), ("Downsview", "Sheppard West"),
    ("Sheppard West", "Wilson"), ("Wilson", "Yorkdale"), ("Yorkdale", "Lawrence West"),
    ("Lawrence West", "Glencairn"), ("Glencairn", "Cedarvale"), ("Cedarvale", "St Clair W"),
    ("St Clair W", "Dupont"), ("Dupont", "Spadina"), ("Spadina", "St George"), ("St George", "Museum"),
    ("Museum", "Queen's Park"), ("Queen's Park", "St Patrick"), ("St Patrick", "Osgoode"),
    ("Osgoode", "St Andrew"), ("St Andrew", "Union"),
    ("Union", "King"), ("King", "Queen"), ("Queen", "Dundas"), ("Dundas", "College"),
    ("College", "Wellesley"), ("Wellesley", "Bloor-Yonge"), ("Bloor-Yonge", "Rosedale"),
    ("Rosedale", "Summerhill"), ("Summerhill", "St Clair"), ("St Clair", "Davisville"),
    ("Davisville", "Eglinton"), ("Eglinton", "Lawrence"), ("Lawrence", "York Mills"),
    ("York Mills", "Sheppard-Yonge"), ("Sheppard-Yonge", "North York Ctr"), ("North York Ctr", "Finch"),
    ("Kipling", "Islington"), ("Islington", "Royal York"), ("Royal York", "Old Mill"),
    ("Old Mill", "Jane"), ("Jane", "Runnymede"), ("Runnymede", "High Park"), ("High Park", "Keele"),
    ("Keele", "Dundas West"), ("Dundas West", "Lansdowne"), ("Lansdowne", "Dufferin"),
    ("Dufferin", "Ossington"), ("Ossington", "Christie"), ("Christie", "Bathurst"),
    ("Bathurst", "Spadina L2"), ("Spadina L2", "St George"), ("St George", "Bay"), ("Bay", "Bloor-Yonge"),
    ("Bloor-Yonge", "Sherbourne"), ("Sherbourne", "Castle Frank"), ("Castle Frank", "Broadview"),
    ("Broadview", "Chester"), ("Chester", "Pape"), ("Pape", "Donlands"), ("Donlands", "Greenwood"),
    ("Greenwood", "Coxwell"), ("Coxwell", "Woodbine"), ("Woodbine", "Main St"),
    ("Main St", "Victoria Park"), ("Victoria Park", "Warden"), ("Warden", "Kennedy"),
    ("Sheppard-Yonge", "Bayview"), ("Bayview", "Bessarion"), ("Bessarion", "Leslie"), ("Leslie", "Don Mills"),
    ("Humber College", "Westmore"), ("Westmore", "Martin Grove"), ("Martin Grove", "Albion"),
    ("Albion", "Stevenson"), ("Stevenson", "Mount Olive"), ("Mount Olive", "Rowntree Mills"),
    ("Rowntree Mills", "Pearldale"), ("Pearldale", "Duncanwoods"), ("Duncanwoods", "Milvan Rumike"),
    ("Milvan Rumike", "Emery"), ("Emery", "Signet Arrow"), ("Signet Arrow", "Norfinch Oakdale"),
    ("Norfinch Oakdale", "Jane and Finch"), ("Jane and Finch", "Driftwood"), ("Driftwood", "Tobermory"),
    ("Tobermory", "Sentinel"), ("Sentinel", "Finch West")
]

edges = [tuple(sorted(e)) for e in edges_raw]
G.add_edges_from(edges)

# Define Key Zones
# "Core" are the high-density Financial District nodes that force transfer to Line 1
core_nodes = ["Union", "St Andrew", "Osgoode", "King", "Queen", "Dundas"]

# "Downtown" includes the broader area, including interchanges on Line 2
downtown_nodes = ["St George", "Bay", "Bloor-Yonge", "Wellesley", "College", "St Patrick", "Queen's Park", "Museum"] + core_nodes

suburb_nodes = [n for n in stations if n not in downtown_nodes]

# Categorize Edges by Line for RL
line_map = {"Line 1": [], "Line 2": [], "Line 4": [], "Line 6": []}
for e in edges:
    u, v = e
    if "Humber" in u or "Finch West" in v or "Sentinel" in u: line_map["Line 6"].append(e)
    elif "Sheppard" in u and "Don Mills" in v: line_map["Line 4"].append(e)
    elif "Kipling" in u or "Kennedy" in v or "Bloor" in u: line_map["Line 2"].append(e)
    else: line_map["Line 1"].append(e)

# -----------------------------
# 2.5 DYNAMIC MAP SCALING
# -----------------------------
all_x = [p[0] for p in pos.values()]
all_y = [p[1] for p in pos.values()]
min_x, max_x = min(all_x), max(all_x)
min_y, max_y = min(all_y), max(all_y)

VIEW_PADDING = 30
VIEW_X = min_x - VIEW_PADDING
VIEW_Y = min_y - VIEW_PADDING
VIEW_W = (max_x - min_x) + (VIEW_PADDING * 2)
VIEW_H = (max_y - min_y) + (VIEW_PADDING * 2)

scale_x = MAP_WIDTH / VIEW_W
scale_y = HEIGHT / VIEW_H
GLOBAL_SCALE = min(scale_x, scale_y)

VIEW_CX = VIEW_X + VIEW_W / 2
VIEW_CY = VIEW_Y + VIEW_H / 2
SCREEN_CX = MAP_WIDTH / 2
SCREEN_CY = HEIGHT / 2

def map_coords(x, y):
    sx = (x - VIEW_CX) * GLOBAL_SCALE + SCREEN_CX
    sy = (y - VIEW_CY) * GLOBAL_SCALE + SCREEN_CY
    return (int(sx), int(sy))

def load_map_image(filename):
    paths = [filename, os.path.join("assets", filename), os.path.join("..", "assets", filename), os.path.join("aurai", "assets", filename)]
    for p in paths:
        if os.path.exists(p): return pygame.image.load(p).convert_alpha()
    return None

raw_map = load_map_image("blob ttc.png")
if raw_map:
    ABSTRACT_W, ABSTRACT_H = 800, 700
    base_map = pygame.transform.smoothscale(raw_map, (ABSTRACT_W, ABSTRACT_H))
    scaled_w = int(ABSTRACT_W * GLOBAL_SCALE)
    scaled_h = int(ABSTRACT_H * GLOBAL_SCALE)
    ttc_map = pygame.transform.smoothscale(base_map, (scaled_w, scaled_h))
    img_screen_x, img_screen_y = map_coords(0, 0)
else:
    ttc_map = pygame.Surface((MAP_WIDTH, HEIGHT))
    ttc_map.fill((30, 30, 30))
    img_screen_x, img_screen_y = 0, 0

# -----------------------------
# 3. AI & SIMULATION LOGIC
# -----------------------------

class QLearningAgent:
    def __init__(self, actions, alpha=0.1, gamma=0.9, epsilon=0.2):
        self.q_table = defaultdict(float)
        self.actions = actions
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.training_mode = True

    def get_action(self, state):
        if self.training_mode and random.random() < self.epsilon:
            return random.choice(self.actions)
        q_values = [self.q_table[(state, a)] for a in self.actions]
        max_q = max(q_values)
        candidates = [i for i, q in enumerate(q_values) if q == max_q]
        return self.actions[random.choice(candidates)]

    def update(self, state, action, reward, next_state):
        if not self.training_mode: return
        current_q = self.q_table[(state, action)]
        next_max_q = max([self.q_table[(next_state, a)] for a in self.actions])
        new_q = current_q + self.alpha * (reward + self.gamma * next_max_q - current_q)
        self.q_table[(state, action)] = new_q

class DailyReporter:
    def __init__(self):
        self.daily_stats = {"total_satisfaction": 0, "total_cost": 0, "peak_congestion": 0, "samples": 0}
        self.last_report = "Waiting for end of day..."
        self.is_loading = False

    def log_step(self, sat, cost, congestion):
        self.daily_stats["total_satisfaction"] += sat
        self.daily_stats["total_cost"] += cost
        self.daily_stats["peak_congestion"] = max(self.daily_stats["peak_congestion"], congestion)
        self.daily_stats["samples"] += 1

    def generate_report(self, day_num, ai_balance):
        if self.daily_stats["samples"] == 0: return
        avg_sat = self.daily_stats["total_satisfaction"] / self.daily_stats["samples"]
        avg_cost = self.daily_stats["total_cost"] / self.daily_stats["samples"]
        peak = self.daily_stats["peak_congestion"]
        val_str = f"{ai_balance:.2f}"
        self.daily_stats = {"total_satisfaction": 0, "total_cost": 0, "peak_congestion": 0, "samples": 0}
        self.is_loading = True
        
        prompt = f"""You are an AI Transit Operator for Day {day_num}.
Daily Stats:
- Avg Customer Satisfaction: {avg_sat:.1f}%
- Avg Hourly Cost: ${int(avg_cost)}
- Peak Congestion Ratio: {peak:.2f} (Target < 1.0)
- Optimization Goal: {val_str} (determines how split you want the optimization of Satisfaction and Cost, 
a Goal of 0.00 means you want to completely optimize cost, while 1.00 means you want to completely optimize Satisfaction)

Write a 1-sentence summary of your performance and 1 reason why you adjusted train frequencies.
Output pure plain text only. Do not use asterisks, markdown, or special formatting characters. Also do not include any new line characters.
"""
        threading.Thread(target=self._call_llm, args=(prompt,)).start()

    def _call_llm(self, prompt):
        try:
            if not HAS_REQUESTS:
                import time; time.sleep(2)
                self.last_report = "AI REPORT (SIM): Satisfaction reasonable. Adjusted L1 frequency for morning rush."
            else:
                headers = {"Authorization": f"Bearer {LLM_CONFIG['token']}", "Content-Type": "application/json"}
                data = {"model": LLM_CONFIG['model'], "prompt": prompt, "max_tokens": 300}
                response = requests.post(LLM_CONFIG['endpoint'], headers=headers, json=data, timeout=8)
                if response.status_code == 200:
                    self.last_report = "AI REPORT: " + response.json()['choices'][0]['text'].strip()
                else:
                    self.last_report = f"AI ERROR {response.status_code}"
        except Exception as e:
            self.last_report = f"AI OFFLINE: {str(e)}"
        self.is_loading = False

class TransitSim:
    def __init__(self):
        self.time = 5.0 
        self.day = 1
        self.vehicles = {edge: 2 for edge in edges}
        self.passenger_load = {edge: 0 for edge in edges}
        self.satisfaction_history = deque(maxlen=200)
        self.cost_history = deque(maxlen=200)
        self.reward_history = deque(maxlen=200) 
        self.action_log = deque(maxlen=50)
        self.log_scroll = 0
        self.passengers_served = 0
        self.total_revenue = 0
        self.base_spawn_rate = 50
        self.ai_enabled = False
        self.time_speed = 1.0
        self.vehicle_capacity = DEFAULT_CAPACITY
        self.current_reward = 0.0
        self.ai_balance = 0.5
        self.actions = ["WAIT", "ADD_L1", "REM_L1", "ADD_L2", "REM_L2", "ADD_L4", "REM_L4", "ADD_L6", "REM_L6"]
        self.agent = QLearningAgent(self.actions)
        self.reporter = DailyReporter()
        self.last_state = None
        self.last_action = None
        self.cost_score = 0
        self.max_possible_cost = len(edges) * 10 * COST_PER_VEHICLE # Max 10 trains per edge
        
    def get_demand_profile(self):
        h = self.time % 24
        if 7 <= h < 10: return 3.0, "INBOUND"
        elif 11 <= h < 14: return 1.5, "MIXED"
        elif 16 <= h < 19: return 3.0, "OUTBOUND"
        elif 22 <= h or h < 5: return 0.2, "RANDOM"
        else: return 0.8, "RANDOM"

    def get_rl_state(self):
        h = self.time % 24
        if 7 <= h < 10: period = "MORN"
        elif 11 <= h < 14: period = "NOON"
        elif 16 <= h < 19: period = "EVE"
        else: period = "OFF"
        cong_levels = []
        for line_name in ["Line 1", "Line 2"]:
            relevant = line_map.get(line_name, [])
            if not relevant: 
                cong_levels.append("LOW")
                continue
            total_load = sum([self.passenger_load[e] for e in relevant])
            total_cap = sum([self.vehicles[e] * self.vehicle_capacity for e in relevant])
            ratio = total_load / total_cap if total_cap > 0 else 1.0
            if ratio > 0.9: cong_levels.append("HIGH")
            elif ratio > 0.5: cong_levels.append("MED")
            else: cong_levels.append("LOW")
        return (period, tuple(cong_levels))

    def get_state_vector(self):
        state = []
        for e in edges:
            load = self.passenger_load[e]
            cap = self.vehicles[e] * self.vehicle_capacity
            state.append(min(load/cap, 2.0) if cap > 0 else 1.0)
        return state

    def apply_action(self, action):
        if action == "WAIT": return
        parts = action.split("_")
        act_type, line_code = parts[0], parts[1]
        line_key = "Line 1"
        if line_code == "L2": line_key = "Line 2"
        elif line_code == "L4": line_key = "Line 4"
        elif line_code == "L6": line_key = "Line 6"
        target_edges = line_map.get(line_key, [])
        delta = 1 if act_type == "ADD" else -1
        if not target_edges: return
        for e in target_edges:
            self.vehicles[e] = max(1, min(10, self.vehicles[e] + delta))
        self.action_log.append(f"AI: {action} ({line_key})")
        self.log_scroll = 0

    def spawn_passengers(self):
        mult, mode = self.get_demand_profile()
        count = int(self.base_spawn_rate * mult * self.time_speed)
        new_load = {e: 0 for e in edges}
        for _ in range(count):
            start, end = None, None
            
            # Logic: Bias traffic towards the true "Core" (Union/King/St Andrew)
            # during rush hours to force transfers onto Line 1 South.
            
            if mode == "INBOUND": 
                start = random.choice(suburb_nodes)
                # 70% chance to go to Financial District, 30% generic downtown
                if random.random() < 0.7:
                    end = random.choice(core_nodes)
                else:
                    end = random.choice(downtown_nodes)
                    
            elif mode == "OUTBOUND": 
                # 70% chance to come from Financial District
                if random.random() < 0.7:
                    start = random.choice(core_nodes)
                else:
                    start = random.choice(downtown_nodes)
                end = random.choice(suburb_nodes)
                
            else: 
                # Mixed/Random traffic
                start, end = random.choice(stations), random.choice(stations)

            if start == end: continue
            
            try:
                path = nx.shortest_path(G, start, end)
                for i in range(len(path)-1):
                    seg = tuple(sorted((path[i], path[i+1])))
                    if seg in new_load: new_load[seg] += 1
            except: pass
            
        for e in edges:
            self.passenger_load[e] = int(self.passenger_load[e] * 0.7) + new_load[e]
        return count

    def calculate_metrics(self):
        total_sat, peak_cong, current_op_cost = 0, 0, 0
        total_segments = len(edges)
        for e in edges:
            n_vehicles = max(1, self.vehicles[e])
            load = self.passenger_load[e]
            capacity = n_vehicles * self.vehicle_capacity
            crowd_ratio = load / capacity
            if crowd_ratio > peak_cong: peak_cong = crowd_ratio
            crowd_score = max(0, 1 - (crowd_ratio / 1.5))
            avg_wait = 15 / n_vehicles
            wait_score = max(0, 1 - (avg_wait / 20))
            seg_sat = (W_CROWD * crowd_score) + (W_WAIT * wait_score) + (W_SPEED * 1.0)
            total_sat += seg_sat
            current_op_cost += n_vehicles * COST_PER_VEHICLE
        avg_sat = (total_sat / total_segments) * 100
        self.satisfaction_history.append(avg_sat)
        self.cost_history.append(current_op_cost)
        
        # --- NEW REWARD CALCULATION ---
        # Goal: Create a "Performance Index" from 0 to 100
        
        # 1. Satisfaction Score (0-100)
        sat_score = avg_sat 
        
        # 2. Cost Efficiency Score (0-100)
        # Use dynamic max cost to prevent zeroing out too early
        # This provides a gradient even at high costs
        raw_cost_score = 100 * (1 - (current_op_cost / self.max_possible_cost))
        
        # 3. Weighted Combination
        weighted_sat = sat_score * self.ai_balance
        weighted_cost = raw_cost_score * (1.0 - self.ai_balance)
        
        self.current_reward = weighted_sat + weighted_cost
        
        # Update UI score variables
        self.cost_score = max(0, min(100, raw_cost_score))
        
        # History tracks the visual score
        self.reward_history.append(self.current_reward)
        self.reporter.log_step(avg_sat, current_op_cost, peak_cong)

    def ai_step(self):
        if not self.ai_enabled: return
        state = self.get_rl_state()
        if self.last_state and self.last_action:
            self.agent.update(self.last_state, self.last_action, self.current_reward, state)
        action = self.agent.get_action(state)
        self.apply_action(action)
        self.last_state = state
        self.last_action = action

    def step(self, dt):
        prev_time = self.time
        minutes_passed = dt * 15 * self.time_speed
        self.time += minutes_passed / 60
        if int(self.time / 24) > int(prev_time / 24):
            self.day += 1
            self.reporter.generate_report(self.day, self.ai_balance)
        new_pax = self.spawn_passengers()
        self.passengers_served += new_pax
        self.total_revenue += new_pax * TICKET_PRICE
        if int(self.time * 2) > int(prev_time * 2): self.ai_step()
        self.calculate_metrics()

# -----------------------------
# 4. UI HELPER CLASSES (Scroll-Aware)
# -----------------------------

class Button:
    def __init__(self, x, y, w, h, text, callback, color=COL_NEUTRAL):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.callback = callback
        self.base_color = color
        self.hover = False

    def draw(self, surf, scroll_y=0):
        # Draw relative to scroll
        draw_rect = self.rect.move(0, -scroll_y)
        col = COL_ACCENT_HOVER if self.hover else self.base_color
        pygame.draw.rect(surf, col, draw_rect, border_radius=6)
        txt = font_bold.render(self.text, True, COL_TEXT)
        surf.blit(txt, (draw_rect.centerx - txt.get_width()//2, draw_rect.centery - txt.get_height()//2))

    def check_event(self, event, scroll_y=0):
        # Check event with scroll offset logic
        if event.type == pygame.MOUSEMOTION:
            # Shift rect up by scroll_y to match screen position
            self.hover = self.rect.move(0, -scroll_y).collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and self.hover:
            self.callback()

class Slider:
    def __init__(self, x, y, w, min_val, max_val, label, is_int=True):
        self.rect = pygame.Rect(x, y, w, 8)
        self.min = min_val
        self.max = max_val
        self.val = (min_val + max_val) / 2
        self.label = label
        self.is_int = is_int
        self.dragging = False
        self.handle_x = x + (w / 2)

    def update_val(self, pos_x):
        rel = pos_x - self.rect.x
        rel = max(0, min(rel, self.rect.w))
        self.val = self.min + (rel / self.rect.w) * (self.max - self.min)
        self.handle_x = self.rect.x + rel

    def draw(self, surf, scroll_y=0):
        draw_rect = self.rect.move(0, -scroll_y)
        # Handle
        handle_pos = (int(self.handle_x), draw_rect.centery)
        
        if self.label:
            val_str = f"{int(self.val)}" if self.is_int else f"{self.val:.2f}"
            lbl = font_ui.render(f"{self.label}: {val_str}", True, COL_TEXT)
            surf.blit(lbl, (draw_rect.x, draw_rect.y - 25))
            
        pygame.draw.rect(surf, COL_NEUTRAL, draw_rect, border_radius=4)
        active_w = self.handle_x - self.rect.x
        pygame.draw.rect(surf, COL_ACCENT, (draw_rect.x, draw_rect.y, active_w, draw_rect.h), border_radius=4)
        pygame.draw.circle(surf, COL_TEXT, handle_pos, 8)

    def check_event(self, event, scroll_y=0):
        draw_rect = self.rect.move(0, -scroll_y)
        handle_center = (int(self.handle_x), draw_rect.centery)
        
        if event.type == pygame.MOUSEBUTTONDOWN:
            if draw_rect.collidepoint(event.pos) or abs(event.pos[0] - handle_center[0]) < 15 and abs(event.pos[1] - handle_center[1]) < 15:
                self.dragging = True
                self.update_val(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP: self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging: self.update_val(event.pos[0])

# -----------------------------
# 5. RENDERING & UI PAGES
# -----------------------------

def format_time_ampm(decimal_hours):
    total_minutes = int(decimal_hours * 60)
    day_mins = total_minutes % 1440
    hours = day_mins // 60
    minutes = day_mins % 60
    period = "AM"
    if hours >= 12: period = "PM"
    display_h = hours % 12
    if display_h == 0: display_h = 12
    return f"{display_h:02d}:{minutes:02d} {period}"

def draw_bezier_curve(surface, color, p1, p2, control, width):
    points = []
    for t in np.linspace(0, 1, 20):
        x = (1-t)**2 * p1[0] + 2*(1-t)*t * control[0] + t**2 * p2[0]
        y = (1-t)**2 * p1[1] + 2*(1-t)*t * control[1] + t**2 * p2[1]
        points.append((x, y))
    pygame.draw.lines(surface, color, False, points, width)

def draw_network(surface, sim, mode, mouse_pos):
    if mode == 2: return
    for u, v in edges:
        edge = tuple(sorted((u, v)))
        p1 = map_coords(*pos[u])
        p2 = map_coords(*pos[v])
        col = (60, 60, 60)
        if mode == 0:
            load = sim.passenger_load[edge]
            cap = sim.vehicles[edge] * sim.vehicle_capacity
            ratio = load / cap if cap > 0 else 1.0
            col = COL_GOOD
            if ratio > 0.8: col = COL_WARN
            if ratio > 1.0: col = COL_BAD
        width = 4 + int(sim.vehicles[edge])
        is_union_loop = False
        control = (0,0)
        if "Union" in edge:
            other = u if v == "Union" else v
            if other == "St Andrew": is_union_loop, cx, cy = True, pos["St Andrew"][0], pos["Union"][1]; control = map_coords(cx, cy)
            elif other == "King": is_union_loop, cx, cy = True, pos["King"][0], pos["Union"][1]; control = map_coords(cx, cy)
        if is_union_loop: draw_bezier_curve(surface, col, p1, p2, control, width)
        else: pygame.draw.line(surface, col, p1, p2, width)
        if mode == 0 and sim.vehicles[edge] > 3:
             mid = ((p1[0]+p2[0])//2, (p1[1]+p2[1])//2)
             pygame.draw.circle(surface, COL_BG, mid, 8)
             v_txt = font_small.render(str(sim.vehicles[edge]), True, COL_TEXT)
             surface.blit(v_txt, (mid[0]-3, mid[1]-6))
    for n in stations:
        p = map_coords(*pos[n])
        dist = math.hypot(mouse_pos[0]-p[0], mouse_pos[1]-p[1])
        is_hovered = dist < 12
        radius = 7 if is_hovered else 4
        pygame.draw.circle(surface, COL_TEXT, p, radius)
        if is_hovered:
             pygame.draw.circle(surface, COL_ACCENT, p, radius + 3, 2)
             display_name = n.replace(" L2", "")
             lbl = font_small.render(display_name, True, COL_TEXT)
             lx, ly = p[0] + 17, p[1] - 5 - lbl.get_height()
             if lx + lbl.get_width() > MAP_WIDTH - 10: lx = p[0] - 17 - lbl.get_width()
             if ly < 10: ly = p[1] + 15
             bg_rect = pygame.Rect(lx - 5, ly - 3, lbl.get_width() + 10, lbl.get_height() + 6)
             pygame.draw.rect(surface, (0,0,0, 200), bg_rect, border_radius=4)
             surface.blit(lbl, (lx, ly))

def draw_graph(surf, data, rect, color, label):
    pygame.draw.rect(surf, (20, 22, 28), rect, border_radius=8)
    if len(data) < 2: return
    max_val, min_val = max(data) if max(data) > 0 else 1, min(data) if min(data) < 0 else 0
    rng = max_val - min_val if max_val != min_val else 1
    points = []
    pad, inner_w, inner_h = 5, rect[2] - 10, rect[3] - 10
    for i, val in enumerate(data):
        x = rect[0] + pad + (i / len(data)) * inner_w
        y = rect[1] + rect[3] - pad - ((val - min_val) / rng * inner_h)
        points.append((x, y))
    if len(points) > 1: pygame.draw.lines(surf, color, False, points, 2)
    lbl = font_small.render(f"{label}: {int(data[-1])}", True, color)
    surf.blit(lbl, (rect[0] + 5, rect[1] - 20))

# --- UI TAB FUNCTIONS (SCROLL-AWARE) ---

def draw_dashboard_tab(screen, sim, bounds, elements, scroll_y=0):
    lx, ly, w, h = bounds
    start_y = ly - scroll_y
    
    card_h = 100
    pygame.draw.rect(screen, (35, 37, 45), (lx, start_y, w, card_h), border_radius=8)
    screen.blit(font_ui.render("Customer Satisfaction", True, COL_SUBTEXT), (lx+15, start_y+15))
    curr_sat = sim.satisfaction_history[-1] if sim.satisfaction_history else 0
    bar_w = w - 30
    pygame.draw.rect(screen, COL_NEUTRAL, (lx+15, start_y+40, bar_w, 10), border_radius=5)
    fill_w = int((curr_sat / 100) * bar_w)
    fill_col = COL_GOOD if curr_sat > 75 else (COL_WARN if curr_sat > 45 else COL_BAD)
    pygame.draw.rect(screen, fill_col, (lx+15, start_y+40, fill_w, 10), border_radius=5)
    screen.blit(font_title.render(f"{curr_sat:.1f}%", True, COL_TEXT), (lx+15 + bar_w - 90, start_y+10))
    curr_cost = sim.cost_history[-1] if sim.cost_history else 0
    screen.blit(font_small.render(f"Operating Cost: ${int(curr_cost):,}/hr", True, COL_SUBTEXT), (lx+15, start_y+65))
    screen.blit(font_small.render(f"Total Served: {sim.passengers_served:,}", True, COL_SUBTEXT), (lx+15 + w//2, start_y+65))

    graph_h = 140
    gy = start_y + card_h + 30
    draw_graph(screen, list(sim.satisfaction_history), (lx, gy, w, graph_h), COL_ACCENT, "Satisfaction")
    draw_graph(screen, list(sim.cost_history), (lx, gy + graph_h + 30, w, graph_h), COL_BAD, "Cost")

    leg_y = gy + graph_h * 2 + 50
    screen.blit(font_bold.render("Map Legend", True, COL_TEXT), (lx, leg_y))
    screen.blit(font_small.render("Line Thickness = Frequency", True, COL_SUBTEXT), (lx, leg_y+25))
    screen.blit(font_small.render("Green = Good Flow", True, COL_GOOD), (lx, leg_y+45))
    screen.blit(font_small.render("Red = Congested", True, COL_BAD), (lx, leg_y+65))
    
    # Calculate logical offset for button rect
    # leg_y is visual, start_y is visual top. Diff is the logical offset from top.
    view_btn_y_offset = (leg_y + 90) - start_y
    elements["btn_view"].rect.topleft = (lx, ly + view_btn_y_offset)
    elements["btn_view"].draw(screen, scroll_y)
    
    return leg_y + 140 - start_y + scroll_y # Returns total height

def draw_ai_tab(screen, sim, bounds, elements, scroll_y=0):
    lx, ly, w, h = bounds
    start_y = ly - scroll_y
    
    # 1. Header & Status
    status_col = COL_GOOD if sim.ai_enabled else COL_NEUTRAL
    status_txt = "ONLINE" if sim.ai_enabled else "OFFLINE"
    pygame.draw.rect(screen, (35, 37, 45), (lx, start_y, w, 60), border_radius=8)
    screen.blit(font_header.render("RL Agent Status:", True, COL_TEXT), (lx+15, start_y+18))
    screen.blit(font_header.render(status_txt, True, status_col), (lx+180, start_y+18))
    
    # 2. Optimization Slider
    slider_y = start_y + 80
    pygame.draw.rect(screen, (35, 37, 45), (lx, slider_y, w, 70), border_radius=8)
    
    # Update real positions for hit testing logic
    elements["slider_balance"].rect.topleft = (lx + 20, ly + 115) # Logical pos (unscrolled y + offset)
    elements["slider_balance"].rect.width = w - 40
    elements["slider_balance"].update_val(elements["slider_balance"].handle_x)
    elements["slider_balance"].draw(screen, scroll_y)
    
    val_str = f"{elements['slider_balance'].val:.2f}"
    label_surf = font_small.render(f"Optimization Goal: {val_str}", True, COL_SUBTEXT)
    screen.blit(label_surf, (lx + 20, slider_y + 10))
    screen.blit(font_small.render("Cost Focus", True, COL_BAD), (lx + 20, slider_y + 50))
    screen.blit(font_small.render("Sat. Focus", True, COL_GOOD), (lx + w - 80, slider_y + 50))
    
    # 3. Reward Signal
    ry = slider_y + 90
    pygame.draw.rect(screen, (35, 37, 45), (lx, ry, w, 100), border_radius=8)
    screen.blit(font_ui.render("Current Performance Score", True, COL_SUBTEXT), (lx+15, ry+15))
    rew = sim.current_reward
    # Now that reward is 0-100, we can color it nicely
    rew_col = COL_GOOD if rew > 75 else (COL_WARN if rew > 40 else COL_BAD)
    
    screen.blit(font_title.render(f"{rew:.1f} / 100", True, rew_col), (lx+15, ry+45))
    screen.blit(font_small.render("Calculated from Sat. & Cost Efficiency", True, COL_TEXT), (lx+15, ry+75))
    
    # 4. Graph
    gy = ry + 110 + 20
    draw_graph(screen, list(sim.reward_history), (lx, gy, w, 120), COL_WARN, "Score History")
    
    # 5. Log
    log_y = gy + 140
    log_h = 150
    pygame.draw.rect(screen, (20, 20, 25), (lx, log_y, w, log_h), border_radius=8)
    screen.blit(font_small.render("> Agent Action Log (Scrollable)", True, COL_ACCENT), (lx+10, log_y+10))
    
    log_content_rect = pygame.Rect(lx, log_y + 30, w, log_h - 40)
    # Only clip if logic visible
    if log_y < HEIGHT and log_y + log_h > 0:
        old_clip = screen.get_clip()
        screen.set_clip(log_content_rect.clip(old_clip))
        log_list = list(sim.action_log)
        line_h = 18
        bottom_y = log_y + log_h - 10
        for i, log in enumerate(reversed(log_list)):
            y_pos = bottom_y - (i * line_h) + sim.log_scroll
            if y_pos < log_y + 20: continue 
            if y_pos > log_y + log_h: continue
            screen.blit(font_mono.render(log, True, COL_TEXT), (lx+15, y_pos - line_h))
        screen.set_clip(old_clip)

    # 6. Report Section
    rep_y = log_y + log_h + 20
    pygame.draw.rect(screen, (25, 30, 40), (lx, rep_y, w, 80), border_radius=8)
    screen.blit(font_bold.render("Daily AI Report", True, COL_TAB_ACTIVE), (lx+10, rep_y+15))
    
    # Update button positions
    elements["btn_view_report"].rect.topleft = (lx + w - 160, ly + (rep_y - start_y) + 20)
    elements["btn_view_report"].draw(screen, scroll_y)
    
    elements["btn_ai"].rect.topleft = (lx, ly + (rep_y - start_y) + 100)
    elements["btn_ai"].draw(screen, scroll_y)
    
    elements["btn_analytics"].rect.topleft = (lx + 200, ly + (rep_y - start_y) + 100)
    elements["btn_analytics"].draw(screen, scroll_y)
    
    return (rep_y + 150 - start_y), pygame.Rect(lx, log_y, w, log_h) # Return total height + log rect

def draw_settings_tab(screen, sim, bounds, elements, scroll_y=0):
    lx, ly, w, h = bounds
    start_y = ly - scroll_y
    screen.blit(font_header.render("Simulation Parameters", True, COL_TEXT), (lx, start_y))
    y_off = start_y + 50
    
    # Offset logic for sliders
    logical_y = ly + 50
    for s in elements["sliders"]:
        s.rect.x = lx
        s.rect.y = logical_y
        s.handle_x = s.rect.x + (s.rect.w * ((s.val - s.min)/(s.max - s.min)))
        s.draw(screen, scroll_y)
        y_off += 80
        logical_y += 80
        
    screen.blit(font_small.render("Note: Higher Time Scale increases CPU usage.", True, COL_WARN), (lx, y_off + 20))
    return logical_y + 50 - ly

# --- HELPER TO DECODE STATE ---
def decode_state(state):
    period, congestion = state
    # e.g. ('MORN', ('HIGH', 'LOW'))
    
    t_map = {"MORN": "Morning Rush", "NOON": "Midday", "EVE": "Evening Rush", "OFF": "Off-Peak"}
    time_str = t_map.get(period, period)
    
    line1 = "L1 OK"
    if congestion[0] == "HIGH": line1 = "L1 Busy"
    elif congestion[0] == "MED": line1 = "L1 Moderate"
    
    line2 = "L2 OK"
    if len(congestion) > 1:
        if congestion[1] == "HIGH": line2 = "L2 Busy"
        elif congestion[1] == "MED": line2 = "L2 Moderate"
        
    return time_str, line1, line2

def decode_action(action):
    # e.g. ADD_L1 -> "Add Train (Line 1)"
    if action == "WAIT": return "Hold (No Change)"
    parts = action.split("_")
    op = "Add Train" if parts[0] == "ADD" else "Remove Train"
    line = parts[1].replace("L", "Line ")
    return f"{op} ({line})"

def draw_analytics_overlay(screen, sim):
    s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    s.fill(COL_OVERLAY_BG)
    screen.blit(s, (0,0))
    
    # Panel Dimensions
    mx, my = 100, 100
    mw, mh = WIDTH-200, HEIGHT-200
    
    # Main Card
    pygame.draw.rect(screen, COL_PANEL, (mx, my, mw, mh), border_radius=12)
    pygame.draw.rect(screen, (50, 50, 60), (mx, my, mw, mh), 2, border_radius=12)
    
    # --- HEADER ---
    screen.blit(font_title.render("AI Strategy Insights", True, COL_TEXT), (mx+30, my+30))
    screen.blit(font_ui.render("Real-time breakdown of Agent decision making", True, COL_SUBTEXT), (mx+30, my+65))
    
    # --- LEFT COLUMN: METRICS BREAKDOWN ---
    col1_x = mx + 30
    col1_y = my + 110
    col1_w = 250
    
    # 1. Total Score
    pygame.draw.rect(screen, (35, 37, 45), (col1_x, col1_y, col1_w, 120), border_radius=8)
    screen.blit(font_bold.render("Performance Score", True, COL_ACCENT), (col1_x+15, col1_y+15))
    
    score_val = sim.current_reward
    score_col = COL_GOOD if score_val > 70 else (COL_WARN if score_val > 40 else COL_BAD)
    
    font_huge = pygame.font.SysFont("Arial", 48, bold=True)
    score_surf = font_huge.render(f"{int(score_val)}", True, score_col)
    screen.blit(score_surf, (col1_x+15, col1_y+45))
    screen.blit(font_ui.render("/ 100", True, COL_SUBTEXT), (col1_x+15 + score_surf.get_width() + 10, col1_y+65))
    
    # 2. Components
    col1_y2 = col1_y + 140
    pygame.draw.rect(screen, (35, 37, 45), (col1_x, col1_y2, col1_w, 160), border_radius=8)
    screen.blit(font_bold.render("Score Components", True, COL_TEXT), (col1_x+15, col1_y2+15))
    
    # Sat
    curr_sat = sim.satisfaction_history[-1] if sim.satisfaction_history else 0
    screen.blit(font_small.render("Customer Happiness", True, COL_SUBTEXT), (col1_x+15, col1_y2+45))
    screen.blit(font_bold.render(f"{int(curr_sat)} / 100", True, COL_GOOD), (col1_x+15, col1_y2+60))
    
    # Cost Efficiency
    screen.blit(font_small.render("Cost Efficiency", True, COL_SUBTEXT), (col1_x+15, col1_y2+95))
    screen.blit(font_bold.render(f"{int(sim.cost_score)} / 100", True, COL_WARN), (col1_x+15, col1_y2+110))
    
    # --- RIGHT COLUMN: STRATEGY TABLE ---
    col2_x = mx + 310
    col2_y = my + 110
    col2_w = mw - 340
    col2_h = mh - 150
    
    pygame.draw.rect(screen, (35, 37, 45), (col2_x, col2_y, col2_w, col2_h), border_radius=8)
    
    # Table Header
    headers = ["Scenario", "Line 1 Status", "Line 2 Status", "AI Best Strategy"]
    col_widths = [120, 100, 100, 200]
    curr_x = col2_x + 20
    for i, h in enumerate(headers):
        screen.blit(font_bold.render(h, True, COL_SUBTEXT), (curr_x, col2_y + 15))
        curr_x += col_widths[i]
        
    pygame.draw.line(screen, (60, 60, 70), (col2_x+10, col2_y+40), (col2_x+col2_w-10, col2_y+40))
    
    # Table Rows (Top States)
    # Find most interesting states (states with highest max Q-value or just visited ones)
    states = list(sim.agent.q_table.keys())
    # Group by state
    state_groups = defaultdict(list) # State -> [(Action, Q)]
    for (s, a) in states:
        state_groups[s].append((a, sim.agent.q_table[(s,a)]))
        
    # Sort states by highest Q-value (most "solved" states)
    sorted_states = sorted(state_groups.keys(), key=lambda s: max([v for k,v in state_groups[s]]), reverse=True)
    
    row_y = col2_y + 55
    for i, state in enumerate(sorted_states[:12]): # Show top 12
        time_str, l1, l2 = decode_state(state)
        
        # Get best action for this state
        actions = state_groups[state]
        best_act, best_q = max(actions, key=lambda x: x[1])
        act_str = decode_action(best_act)
        
        # Color code action
        act_col = COL_TEXT
        if "Add" in act_str: act_col = COL_GOOD
        elif "Remove" in act_str: act_col = COL_BAD
        elif "Hold" in act_str: act_col = COL_SUBTEXT
        
        # Draw Row
        curr_x = col2_x + 20
        screen.blit(font_ui.render(time_str, True, COL_TEXT), (curr_x, row_y))
        curr_x += col_widths[0]
        
        l1_col = COL_BAD if "Busy" in l1 else (COL_WARN if "Mod" in l1 else COL_GOOD)
        screen.blit(font_ui.render(l1, True, l1_col), (curr_x, row_y))
        curr_x += col_widths[1]
        
        l2_col = COL_BAD if "Busy" in l2 else (COL_WARN if "Mod" in l2 else COL_GOOD)
        screen.blit(font_ui.render(l2, True, l2_col), (curr_x, row_y))
        curr_x += col_widths[2]
        
        screen.blit(font_ui.render(act_str, True, act_col), (curr_x, row_y))
        
        row_y += 30
        
    screen.blit(font_ui.render("Press SPACE or click outside to close", True, COL_ACCENT), (mx+mw-300, my+mh-40))

def draw_report_overlay(screen, sim):
    s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    s.fill(COL_OVERLAY_BG)
    screen.blit(s, (0,0))
    
    mx, my, mw, mh = WIDTH//2 - 300, HEIGHT//2 - 200, 600, 400
    pygame.draw.rect(screen, COL_PANEL, (mx, my, mw, mh), border_radius=12)
    pygame.draw.rect(screen, COL_ACCENT, (mx, my, mw, mh), 2, border_radius=12)
    
    screen.blit(font_title.render("Daily AI Report", True, COL_TEXT), (mx+20, my+20))
    
    # Wrap Text
    report_text = sim.reporter.last_report
    words = report_text.split(' ')
    lines = []
    curr_line = ""
    for word in words:
        test_line = curr_line + word + " "
        if font_ui.size(test_line)[0] < mw - 40:
            curr_line = test_line
        else:
            lines.append(curr_line)
            curr_line = word + " "
    lines.append(curr_line)
    
    for i, line in enumerate(lines):
        screen.blit(font_ui.render(line, True, COL_TEXT), (mx+20, my+70 + i*25))
        
    screen.blit(font_ui.render("Press SPACE to close", True, COL_SUBTEXT), (mx+20, my+mh-40))

def main():
    clock = pygame.time.Clock()
    sim = TransitSim()
    
    # Dynamic Constants
    LEFT_MARGIN = MAP_WIDTH + 20
    PANEL_W = UI_WIDTH - 40
    HEADER_HEIGHT = 180
    
    # Global UI State
    ui_scroll_y = 0
    max_ui_scroll = 0
    
    # UI Elements
    btn_view = Button(0, 0, 180, 40, "View: Heatmap", lambda: None)
    def toggle_view():
        global view_mode
        view_mode = (view_mode + 1) % 3
        modes = ["Heatmap", "Simple", "Hidden"]
        btn_view.text = f"View: {modes[view_mode]}"
    btn_view.callback = toggle_view
    global view_mode
    view_mode = 0
    
    btn_ai = Button(0, 0, 180, 40, "Enable AI", lambda: None, color=COL_ACCENT)
    def toggle_ai():
        sim.ai_enabled = not sim.ai_enabled
        btn_ai.text = "Disable AI" if sim.ai_enabled else "Enable AI"
        btn_ai.base_color = COL_BAD if sim.ai_enabled else COL_ACCENT
    btn_ai.callback = toggle_ai
    
    show_analytics = False
    btn_analytics = Button(0, 0, 180, 40, "Open AI Analytics", lambda: None, color=COL_NEUTRAL)
    def toggle_analytics():
        nonlocal show_analytics
        show_analytics = not show_analytics
    btn_analytics.callback = toggle_analytics
    
    show_report = False
    btn_view_report = Button(0, 0, 140, 35, "View Report", lambda: None)
    def toggle_report():
        nonlocal show_report
        show_report = not show_report
    btn_view_report.callback = toggle_report

    slider_spawn = Slider(0, 0, PANEL_W, 10, 300, "Passenger Volume")
    slider_spawn.val = 50
    slider_speed = Slider(0, 0, PANEL_W, 1.0, 5.0, "Time Scale", is_int=False)
    slider_speed.val = 1.0
    slider_cap = Slider(0, 0, PANEL_W, 50, 400, "Train Capacity")
    slider_cap.val = 150
    
    slider_balance = Slider(0, 0, 200, 0.0, 1.0, "", is_int=False)
    slider_balance.val = 0.5
    
    elements = {
        "btn_view": btn_view, 
        "btn_ai": btn_ai,
        "btn_analytics": btn_analytics,
        "btn_view_report": btn_view_report,
        "sliders": [slider_spawn, slider_speed, slider_cap],
        "slider_balance": slider_balance
    }
    
    tabs = ["Dashboard", "AI Agent", "Settings"]
    current_tab = 0
    tab_buttons = []
    tab_w = PANEL_W // 3
    for i, t in enumerate(tabs):
        def make_cb(idx): return lambda: set_tab(idx)
        def set_tab(idx): 
            nonlocal current_tab, ui_scroll_y
            current_tab = idx
            ui_scroll_y = 0 # Reset scroll on tab change
        b = Button(LEFT_MARGIN + i*tab_w, 130, tab_w-2, 35, t, make_cb(i), COL_TAB_INACTIVE)
        tab_buttons.append(b)

    running = True
    log_rect = pygame.Rect(0,0,0,0) # Tracks location of internal AI log
    
    while running:
        dt = clock.tick(FPS) / 1000.0
        mouse_pos = pygame.mouse.get_pos()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            
            if show_analytics:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE: show_analytics = False
                if event.type == pygame.MOUSEBUTTONDOWN and (mouse_pos[0] < 100 or mouse_pos[0] > WIDTH-100): show_analytics = False
            elif show_report:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE: show_report = False
                if event.type == pygame.MOUSEBUTTONDOWN and (mouse_pos[0] < WIDTH//2 - 300 or mouse_pos[0] > WIDTH//2 + 300): show_report = False
            else:
                # Handle Main UI Scroll
                if event.type == pygame.MOUSEWHEEL:
                    # If over the internal log, scroll that
                    if current_tab == 1 and log_rect.collidepoint(mouse_pos):
                        sim.log_scroll += event.y * 20
                        if sim.log_scroll < 0: sim.log_scroll = 0
                        max_log_scroll = max(0, len(sim.action_log) * 18 - 100)
                        if sim.log_scroll > max_log_scroll: sim.log_scroll = max_log_scroll
                    # Otherwise scroll main panel if mouse is on right side
                    elif mouse_pos[0] > MAP_WIDTH:
                        ui_scroll_y -= event.y * 30
                        if ui_scroll_y < 0: ui_scroll_y = 0
                        if ui_scroll_y > max_ui_scroll: ui_scroll_y = max_ui_scroll

                # UI Interactions
                for b in tab_buttons: b.check_event(event)
                
                # We need to pass the scroll offset to input checks
                if current_tab == 0: 
                    btn_view.check_event(event, ui_scroll_y)
                if current_tab == 1: 
                    btn_ai.check_event(event, ui_scroll_y)
                    btn_analytics.check_event(event, ui_scroll_y)
                    btn_view_report.check_event(event, ui_scroll_y)
                    elements["slider_balance"].check_event(event, ui_scroll_y)
                if current_tab == 2: 
                    for s in elements["sliders"]: s.check_event(event, ui_scroll_y)
            
        if not show_analytics and not show_report:
            sim.base_spawn_rate = slider_spawn.val
            sim.time_speed = slider_speed.val
            sim.vehicle_capacity = slider_cap.val
            sim.ai_balance = elements["slider_balance"].val
            sim.step(dt)
        
        screen.fill(COL_BG)
        screen.blit(ttc_map, (img_screen_x, img_screen_y))
        draw_network(screen, sim, view_mode, mouse_pos)
        
        # --- UI Panel Drawing ---
        # 1. Background
        pygame.draw.rect(screen, COL_PANEL, (MAP_WIDTH, 0, UI_WIDTH, HEIGHT))
        pygame.draw.line(screen, (0,0,0), (MAP_WIDTH, 0), (MAP_WIDTH, HEIGHT), 2)
        
        # 2. Fixed Header
        lx = LEFT_MARGIN
        time_str = format_time_ampm(sim.time)
        profile, mode = sim.get_demand_profile()
        
        screen.blit(font_title.render("AURAI Dashboard", True, COL_ACCENT), (lx, 20))
        screen.blit(font_ui.render(f"Sim Time: {time_str} (Day {sim.day})", True, COL_TEXT), (lx, 60))
        mode_col = COL_WARN if "Rush" in mode or profile > 1.5 else COL_GOOD
        if mode == "INBOUND": mode_col = COL_WARN
        if mode == "OUTBOUND": mode_col = COL_BAD
        screen.blit(font_ui.render(f"Traffic Mode: {mode}", True, mode_col), (lx, 85))
        
        for i, b in enumerate(tab_buttons):
            b.base_color = COL_TAB_ACTIVE if i == current_tab else COL_TAB_INACTIVE
            b.draw(screen)
            
        # 3. Scrollable Content Area
        # Clip everything below header to the panel area
        content_rect = pygame.Rect(MAP_WIDTH, HEADER_HEIGHT, UI_WIDTH, HEIGHT - HEADER_HEIGHT)
        old_clip = screen.get_clip()
        screen.set_clip(content_rect)
        
        content_bounds = (lx, HEADER_HEIGHT + 20, PANEL_W, HEIGHT)
        content_h = 0
        
        if current_tab == 0:
            content_h = draw_dashboard_tab(screen, sim, content_bounds, elements, ui_scroll_y)
        elif current_tab == 1:
            content_h, log_rect = draw_ai_tab(screen, sim, content_bounds, elements, ui_scroll_y)
        elif current_tab == 2:
            content_h = draw_settings_tab(screen, sim, content_bounds, elements, ui_scroll_y)
            
        # Update max scroll based on drawn content
        # If content height > available view height, enable scroll
        view_h = HEIGHT - HEADER_HEIGHT - 40
        max_ui_scroll = max(0, content_h - view_h + 100) # Extra buffer
        
        screen.set_clip(old_clip)

        if show_analytics: draw_analytics_overlay(screen, sim)
        if show_report: draw_report_overlay(screen, sim)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()