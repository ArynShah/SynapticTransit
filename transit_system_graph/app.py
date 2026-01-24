# Save as app.py
# Run with: streamlit run app.py

import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
import random
import time

st.set_page_config(page_title="Transit Network Simulator", layout="wide")

st.title("🚇 Transit Network Simulator")
st.caption("Dynamic passenger loads across multiple transit lines")

# -------------------------------
# Network definition
# -------------------------------
G = nx.MultiDiGraph()

stations = list("ABCDEFGHIJK")
G.add_nodes_from(stations)

# Transit lines and edges
lines = {
    "Red":  [('A','B'), ('B','C'), ('C','D'), ('D','E')],
    "Blue": [('A','C'), ('C','F'), ('F','I')],
    "Green":[('B','F'), ('F','G'), ('G','H')],
    "Yellow":[('D','G'), ('G','J'), ('J','K')],
    "Purple":[('E','H'), ('H','K')]
}

line_colors = {
    "Red": "#e74c3c",
    "Blue": "#3498db",
    "Green": "#2ecc71",
    "Yellow": "#f1c40f",
    "Purple": "#9b59b6"
}

for line, edges in lines.items():
    for u, v in edges:
        G.add_edge(u, v, line=line)

# Fixed layout for stability
pos = nx.spring_layout(G, seed=42)

# -------------------------------
# Sidebar controls
# -------------------------------
st.sidebar.header("Simulation Controls")

num_passengers = st.sidebar.slider("Max passengers per station", 10, 200, 80)
scenario = st.sidebar.selectbox(
    "Scenario",
    ["Normal", "Rush Hour", "Major Event"]
)

speed = st.sidebar.slider("Animation speed (seconds)", 0.1, 1.5, 0.6)

# -------------------------------
# Passenger load generator
# -------------------------------
def generate_load():
    if scenario == "Normal":
        return {n: random.randint(0, num_passengers//4) for n in G.nodes}
    elif scenario == "Rush Hour":
        return {n: random.randint(num_passengers//3, num_passengers//1.5) for n in G.nodes}
    else:  # Major Event
        hub = random.choice(list(G.nodes))
        load = {n: random.randint(0, num_passengers//3) for n in G.nodes}
        load[hub] = random.randint(num_passengers//1.3, num_passengers)
        return load

# -------------------------------
# Drawing function
# -------------------------------
def draw_network(active_line=None, node_load=None):
    fig, ax = plt.subplots(figsize=(7,5))
    ax.set_facecolor("#f7f7f7")

    # Draw nodes
    nx.draw_networkx_nodes(
        G, pos,
        node_size=[300 + node_load[n]*3 for n in G.nodes],
        node_color=list(node_load.values()),
        cmap=plt.cm.OrRd,
        ax=ax
    )

    # Draw labels
    nx.draw_networkx_labels(G, pos, font_size=10, font_weight="bold", ax=ax)

    # Draw edges
    for line, edges in lines.items():
        if active_line and line != active_line:
            continue

        nx.draw_networkx_edges(
            G, pos,
            edgelist=edges,
            width=3,
            edge_color=line_colors[line],
            ax=ax,
            alpha=0.85
        )

    # Legend
    for line, color in line_colors.items():
        if active_line and line != active_line:
            continue
        ax.plot([], [], color=color, label=line, linewidth=4)

    ax.legend(title="Transit Lines", loc="upper left")
    ax.axis("off")

    return fig

# -------------------------------
# Tabs
# -------------------------------
tabs = st.tabs(["🌐 Network Overview"] + [f"🚇 {line} Line" for line in lines])

placeholders = [tab.empty() for tab in tabs]

# -------------------------------
# Simulation loop
# -------------------------------
for _ in range(15):
    node_load = generate_load()

    # Overview tab
    fig = draw_network(node_load=node_load)
    placeholders[0].pyplot(fig, clear_figure=True)

    # Individual line tabs
    for i, line in enumerate(lines, start=1):
        fig = draw_network(active_line=line, node_load=node_load)
        placeholders[i].pyplot(fig, clear_figure=True)

    time.sleep(speed)

st.success("Simulation complete 🎉")
