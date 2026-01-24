import streamlit as st
import networkx as nx
import random
import matplotlib.pyplot as plt
import time

# -----------------------------
# CONFIG
# -----------------------------
TIME_STEP_MIN = 10
VEHICLE_CAPACITY = 30
COST_PER_VEHICLE = 5

W_WAIT = 0.4
W_STOPS = 0.3
W_CONGESTION = 0.3

# -----------------------------
# NETWORK SETUP
# -----------------------------
G = nx.Graph()

stations = ["Downtown", "Midtown", "Uptown", "SuburbA", "SuburbB", "SuburbC"]
G.add_nodes_from(stations)

edges = [
    tuple(sorted(e)) for e in [
        ("Downtown", "Midtown"),
        ("Midtown", "Uptown"),
        ("Uptown", "SuburbA"),
        ("Uptown", "SuburbB"),
        ("Midtown", "SuburbC")
    ]
]

G.add_edges_from(edges)

pos = nx.spring_layout(G, seed=42)

# Vehicles per edge
vehicles = {edge: 1 for edge in edges}

# -----------------------------
# PASSENGER MODEL
# -----------------------------
class Passenger:
    def __init__(self, origin, destination):
        self.origin = origin
        self.destination = destination
        self.path = nx.shortest_path(G, origin, destination)
        self.wait_time = 0
        self.congestion = 0
        self.stops = len(self.path) - 1
        self.satisfaction = 0

    def compute_satisfaction(self):
        wait_score = 1 - min(self.wait_time / 15, 1)
        stop_score = 1 - min(self.stops / 6, 1)
        congestion_score = 1 - min(self.congestion / 1, 1)

        self.satisfaction = (
            W_WAIT * wait_score +
            W_STOPS * stop_score +
            W_CONGESTION * congestion_score
        )
        return self.satisfaction

# -----------------------------
# DEMAND MODEL
# -----------------------------
def spawn_passengers(current_time):
    passengers = []
    volume = random.randint(20, 40)

    for _ in range(volume):
        if current_time >= 17:  # 5PM commute
            origin = "Downtown"
            destination = random.choice(["SuburbA", "SuburbB", "SuburbC"])
        else:
            origin = random.choice(stations)
            destination = random.choice(stations)

        if origin != destination:
            passengers.append(Passenger(origin, destination))

    return passengers

# -----------------------------
# SIMULATION STEP
# -----------------------------
def simulate_step(passengers):
    edge_loads = {edge: 0 for edge in edges}

    # Count edge loads
    for p in passengers:
        for i in range(len(p.path) - 1):
            edge = tuple(sorted((p.path[i], p.path[i+1])))

            if edge not in edge_loads:
                continue  # ✅ now correctly inside the loop

            edge_loads[edge] += 1

    # Compute congestion & satisfaction
    for p in passengers:
        congestion = 0
        wait = 0

        for i in range(len(p.path) - 1):
            edge = tuple(sorted((p.path[i], p.path[i+1])))
            capacity = vehicles[edge] * VEHICLE_CAPACITY

            if edge_loads[edge] > capacity:
                congestion += edge_loads[edge] / capacity
                wait += 5

        p.congestion = congestion
        p.wait_time = wait
        p.compute_satisfaction()

    avg_satisfaction = sum(p.satisfaction for p in passengers) / len(passengers)
    return avg_satisfaction, edge_loads

# -----------------------------
# OPTIMIZATION
# -----------------------------
def optimize(edge_loads):
    for edge, load in edge_loads.items():
        capacity = vehicles[edge] * VEHICLE_CAPACITY
        if load > capacity:
            vehicles[edge] += 1

# -----------------------------
# STREAMLIT UI
# -----------------------------
st.title("🚇 Transit Network Satisfaction Optimizer")

steps = st.slider("Simulation Steps (10 min each)", 5, 30, 15)
start_time = st.slider("Start Hour", 6, 20, 17)

chart = st.empty()
network_plot = st.empty()

satisfaction_history = []
current_time = start_time

for step in range(steps):
    passengers = spawn_passengers(current_time)
    avg_sat, edge_loads = simulate_step(passengers)
    optimize(edge_loads)

    satisfaction_history.append(avg_sat)

    # Plot satisfaction
    fig, ax = plt.subplots()
    ax.plot(satisfaction_history, marker="o")
    ax.set_ylim(0, 1)
    ax.set_ylabel("Avg Satisfaction")
    ax.set_xlabel("Timestep")
    chart.pyplot(fig)

    # Plot network congestion
    fig2, ax2 = plt.subplots()
    widths = []
    for e in edges:
        load = edge_loads[e]
        widths.append(1 + load / 10)

    nx.draw(G, pos, with_labels=True, width=widths, ax=ax2)
    network_plot.pyplot(fig2)

    current_time += 1
    time.sleep(0.4)

st.success("Simulation Complete")

st.subheader("📊 Recommendations")
for edge, v in vehicles.items():
    st.write(f"{edge}: {v} vehicles assigned (cost = {v * COST_PER_VEHICLE})")
