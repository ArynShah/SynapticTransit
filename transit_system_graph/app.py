import pygame
import networkx as nx
import random
import math

pygame.init()

WIDTH, HEIGHT = 400, 331
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("AURAI – TTC Simulation")

ttc_map = pygame.image.load("assets/ttc_map.png").convert_alpha()


# -----------------------------
# 1. CONFIGURATION
# -----------------------------
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 1000
MAP_AREA_WIDTH = 600  # Reserve right side for UI
FPS = 60
# Scale map to fit left panel
ttc_map = pygame.transform.smoothscale(
    ttc_map,
    (MAP_AREA_WIDTH, SCREEN_HEIGHT)
)

# Simulation Weights
VEHICLE_CAPACITY = 30
COST_PER_VEHICLE = 5
W_WAIT = 0.4
W_STOPS = 0.3
W_CONGESTION = 0.3

# Colors
WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
UI_BG = (230, 230, 230)
BLUE_TTC = (0, 80, 200)
RED_CONGESTION = (220, 50, 50)
GREEN_OK = (50, 180, 50)
GRAY_TRACK = (200, 200, 200)
ORANGE_SLIDER = (255, 140, 0)

# -----------------------------
# 2. UI WIDGET CLASSES
# -----------------------------
class Slider:
    def __init__(self, x, y, w, h, min_val, max_val, initial, label):
        self.rect = pygame.Rect(x, y, w, h)
        self.min_val = min_val
        self.max_val = max_val
        self.val = initial
        self.label = label
        self.dragging = False
        self.handle_rect = pygame.Rect(x, y, 20, h + 10)
        self.update_handle()

    def update_handle(self):
        # Map value to x position
        ratio = (self.val - self.min_val) / (self.max_val - self.min_val)
        self.handle_rect.centerx = self.rect.x + (self.rect.width * ratio)
        self.handle_rect.centery = self.rect.centery

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.handle_rect.collidepoint(event.pos):
                self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                rel_x = event.pos[0] - self.rect.x
                rel_x = max(0, min(rel_x, self.rect.width))
                ratio = rel_x / self.rect.width
                self.val = self.min_val + (self.max_val - self.min_val) * ratio
                self.update_handle()

    def draw(self, screen, font):
        # Draw Label
        label_surf = font.render(f"{self.label}: {int(self.val)}", True, BLACK)
        screen.blit(label_surf, (self.rect.x, self.rect.y - 25))
        
        # Draw Bar
        pygame.draw.rect(screen, (180, 180, 180), self.rect, border_radius=5)
        # Draw Handle
        pygame.draw.rect(screen, ORANGE_SLIDER, self.handle_rect, border_radius=5)

# -----------------------------
# 3. NETWORK DATA
# -----------------------------
G = nx.Graph()

stations = [
    "Finch", "North York Ctr", "Sheppard", "York Mills",
    "St Clair", "Eglinton", "Davisville", "Summerhill", "Rosedale",
    "Bloor-Yonge", "Dundas", "Queen", "King", "Union", "St George",
    "Spadina", "Bathurst", "Kipling", "Islington"
]
G.add_nodes_from(stations)

# Abstract coordinates for the map
pos = {
    "Finch": (0, 5), "North York Ctr": (0, 4), "Sheppard": (0, 3),
    "York Mills": (0, 2), "Eglinton": (0, 1), "St Clair": (0, 0),
    "Davisville": (0, -0.5), "Summerhill": (0, -1), "Rosedale": (0, -2),
    "Bloor-Yonge": (0, -3), "Dundas": (1, -3), "Queen": (2, -3),
    "King": (3, -3), "Union": (4, -3), "St George": (-1, -3),
    "Spadina": (-2, -3), "Bathurst": (-3, -3), "Islington": (-4, -3),
    "Kipling": (-5, -3)
}

edges_raw = [
    ("Finch", "North York Ctr"), ("North York Ctr", "Sheppard"),
    ("Sheppard", "York Mills"), ("York Mills", "St Clair"),
    ("St Clair", "Eglinton"), ("Eglinton", "Davisville"),
    ("Davisville", "Summerhill"), ("Summerhill", "Rosedale"),
    ("Rosedale", "Bloor-Yonge"), ("Bloor-Yonge", "Dundas"),
    ("Dundas", "Queen"), ("Queen", "King"), ("King", "Union"),
    ("Kipling", "Islington"), ("Islington", "Bathurst"),
    ("Bathurst", "Spadina"), ("Spadina", "St George"),
    ("St George", "Bloor-Yonge")
]
edges = [tuple(sorted(e)) for e in edges_raw]
G.add_edges_from(edges)

# Global Simulation State
vehicles = {edge: 1 for edge in edges}
edge_loads = {edge: 0 for edge in edges}
satisfaction_history = []

# -----------------------------
# 4. SIMULATION LOGIC
# -----------------------------
class Passenger:
    def __init__(self, origin, destination):
        self.origin = origin
        self.destination = destination
        try:
            self.path = nx.shortest_path(G, origin, destination)
        except:
            self.path = [origin]
        self.wait_time = 0
        self.congestion = 0
        self.stops = len(self.path) - 1
        self.satisfaction = 0

    def compute_satisfaction(self):
        # Simple decay functions
        wait_score = max(0, 1 - (self.wait_time / 20))
        stop_score = max(0, 1 - (self.stops / 8))
        congestion_score = max(0, 1 - (self.congestion / 1.5))
        
        self.satisfaction = (W_WAIT * wait_score + 
                             W_STOPS * stop_score + 
                             W_CONGESTION * congestion_score)
        return self.satisfaction

def get_rush_hour_profile(hour):
    """Returns (volume_multiplier, origin_type) based on time"""
    # Morning Rush (7am - 9am): People go Downtown
    if 7 <= hour <= 9:
        return 2.5, "inbound"
    # Lunch Rush (11am - 1pm): People move randomly in center
    elif 11 <= hour <= 13:
        return 1.5, "mixed"
    # Evening Rush (5pm - 7pm): People leave Union/Downtown
    elif 17 <= hour <= 19:
        return 3.0, "outbound"
    # Night/Off-peak
    else:
        return 0.5, "random"

def spawn_passengers(hour, base_volume):
    passengers = []
    multiplier, mode = get_rush_hour_profile(hour)
    volume = int(base_volume * multiplier)
    
    # Define zones
    downtown = ["Union", "King", "Queen", "Dundas", "St George", "Bloor-Yonge"]
    suburbs = [s for s in stations if s not in downtown]

    for _ in range(volume):
        origin, dest = None, None
        
        if mode == "inbound":
            origin = random.choice(suburbs)
            dest = random.choice(downtown)
        elif mode == "outbound":
            origin = random.choice(downtown)
            dest = random.choice(suburbs)
        else:
            origin = random.choice(stations)
            dest = random.choice(stations)

        if origin != dest:
            passengers.append(Passenger(origin, dest))
            
    return passengers, mode

def optimize_network_simple(loads):
    """Placeholder for your RL Agent. Currently simple heuristic."""
    for edge, load in loads.items():
        capacity = vehicles[edge] * VEHICLE_CAPACITY
        # Heuristic: If overcrowded, add vehicle
        if load > capacity:
            vehicles[edge] += 1
        # Heuristic: If empty, remove vehicle (save cost)
        elif load < capacity * 0.2 and vehicles[edge] > 1:
            vehicles[edge] -= 1

# -----------------------------
# 5. RENDERING HELPERS
# -----------------------------
def to_screen(coord):
    x, y = coord
    scale = 70
    center_x = MAP_AREA_WIDTH // 2
    center_y = SCREEN_HEIGHT // 2 - 50
    return (center_x + x * scale, center_y - y * scale)

def draw_chart(surface, data, rect):
    x, y, w, h = rect
    pygame.draw.rect(surface, WHITE, rect)
    pygame.draw.rect(surface, BLACK, rect, 2)
    
    if len(data) < 2: return

    # Limit history to fit width
    if len(data) > w: data = data[-w:]
    
    points = []
    for i, val in enumerate(data):
        px = x + (i / len(data)) * w
        py = y + h - (val * h)  # Val 0-1
        points.append((px, py))
        
    if len(points) > 1:
        pygame.draw.lines(surface, BLUE_TTC, False, points, 2)

# -----------------------------
# 6. MAIN LOOP
# -----------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("TTC RL Environment Simulator")
    clock = pygame.time.Clock()
    font_ui = pygame.font.SysFont("Arial", 16)
    font_map = pygame.font.SysFont("Arial", 12, bold=True)

    # UI Elements
    slider_speed = Slider(950, 100, 200, 20, 100, 2000, 500, "Sim Delay (ms)")
    slider_vol = Slider(950, 180, 200, 20, 10, 200, 50, "Base Traffic Vol")
    
    sliders = [slider_speed, slider_vol]

    # Sim State
    sim_hour = 6.0 # Start 6 AM
    running = True
    last_step = pygame.time.get_ticks()
    current_mode = "random"

    while running:
        mouse_pos = pygame.mouse.get_pos()
        
        # --- Event Handling ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            for s in sliders:
                s.handle_event(event)

        # --- Simulation Step ---
        current_time = pygame.time.get_ticks()
        if current_time - last_step > slider_speed.val:
            sim_hour += 0.25 # 15 min steps
            if sim_hour >= 24: sim_hour = 0
            
            passengers, current_mode = spawn_passengers(sim_hour, slider_vol.val)
            
            # Reset Loads
            current_loads = {e: 0 for e in edges}
            
            # Route Passengers
            for p in passengers:
                for i in range(len(p.path) - 1):
                    edge = tuple(sorted((p.path[i], p.path[i+1])))
                    if edge in current_loads:
                        current_loads[edge] += 1

            # Calc Stats
            sat_sum = 0
            for p in passengers:
                p.congestion = 0
                for i in range(len(p.path) - 1):
                    edge = tuple(sorted((p.path[i], p.path[i+1])))
                    cap = vehicles[edge] * VEHICLE_CAPACITY
                    if current_loads[edge] > cap:
                        p.congestion += 1
                sat_sum += p.compute_satisfaction()
            
            avg = sat_sum / len(passengers) if passengers else 1
            satisfaction_history.append(avg)
            
            # RL / Optimization Hook
            optimize_network_simple(current_loads)
            edge_loads.update(current_loads)
            
            last_step = current_time

        # --- Drawing ---
        screen.fill(WHITE)
        
        # Draw Map Area Background
        screen.blit(ttc_map, (0, 0))
        
        # 1. Draw Edges
        for u, v in edges:
            edge = tuple(sorted((u, v)))
            start = to_screen(pos[u])
            end = to_screen(pos[v])

            load = edge_loads.get(edge, 0)
            capacity = vehicles[edge] * VEHICLE_CAPACITY
            thickness = max(2, min(25, int(load / 8)))
            
            color = GREEN_OK
            if load > capacity: color = RED_CONGESTION
            elif load > capacity * 0.8: color = (200, 200, 50) # Warning
            
            pygame.draw.line(screen, color, start, end, thickness)
            
            # Draw Vehicle Number (Small)
            mx, my = (start[0]+end[0])//2, (start[1]+end[1])//2
            v_surf = font_map.render(str(vehicles[edge]), True, BLACK)
            pygame.draw.circle(screen, WHITE, (mx, my), 8)
            screen.blit(v_surf, (mx-3, my-5))

        # 2. Draw Nodes (With Hover Logic)
        for station_name, coord in pos.items():
            sp = pos[station_name]
            dist = math.hypot(mouse_pos[0]-sp[0], mouse_pos[1]-sp[1])
            
            is_hovered = dist < 15
            radius = 10 if is_hovered else 6
            color = BLUE_TTC if is_hovered else BLACK
            
            pygame.draw.circle(screen, WHITE, sp, radius + 2)
            pygame.draw.circle(screen, color, sp, radius)
            
            # Only draw text if hovered or close
            if is_hovered:
                lbl = font_ui.render(station_name, True, BLACK, WHITE)
                screen.blit(lbl, (sp[0]+12, sp[1]-10))

        # --- Draw UI Panel ---
        pygame.draw.rect(screen, UI_BG, (MAP_AREA_WIDTH, 0, SCREEN_WIDTH-MAP_AREA_WIDTH, SCREEN_HEIGHT))
        
        # Sliders
        for s in sliders:
            s.draw(screen, font_ui)
            
        # Stats
        h_text = f"{int(sim_hour):02d}:{int((sim_hour%1)*60):02d}"
        screen.blit(font_ui.render(f"Time: {h_text}", True, BLACK), (950, 30))
        screen.blit(font_ui.render(f"Mode: {current_mode.upper()}", True, BLUE_TTC), (950, 55))
        
        # Chart
        screen.blit(font_ui.render("Satisfaction History", True, BLACK), (950, 380))
        draw_chart(screen, satisfaction_history, (950, 400, 230, 150))
        
        # Legend
        ly = 600
        screen.blit(font_ui.render("Legend:", True, BLACK), (950, ly))
        pygame.draw.circle(screen, GREEN_OK, (960, ly+30), 5)
        screen.blit(font_ui.render("Good Flow", True, BLACK), (975, ly+20))
        pygame.draw.circle(screen, RED_CONGESTION, (960, ly+55), 5)
        screen.blit(font_ui.render("Congested", True, BLACK), (975, ly+45))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()