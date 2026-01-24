# Save this as app.py and run with: streamlit run app.py

import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
import random
import time

st.title("Quick Transit Network Map Demo")

# --- Create the network ---
G = nx.MultiDiGraph()
stations = ['A','B','C','D','E']
for s in stations:
    G.add_node(s)

# Add edges (lines)
G.add_edge('A', 'B', line='Red')
G.add_edge('B', 'C', line='Red')
G.add_edge('C', 'D', line='Red')
G.add_edge('D', 'E', line='Red')
G.add_edge('A', 'C', line='Blue')
G.add_edge('C', 'E', line='Blue')

# Node positions for plotting (layout)
pos = nx.spring_layout(G, seed=42)

# Sidebar controls
num_passengers = st.sidebar.slider("Number of passengers", 1, 50, 10)
scenario = st.sidebar.selectbox("Scenario", ["Normal", "Rush Hour", "Event"])

# --- Simulation loop ---
placeholder = st.empty()  # for dynamic plotting

for t in range(10):  # 10 timesteps for demo
    # Randomly generate "passenger load" at each node
    if scenario == "Normal":
        node_load = [random.randint(0, num_passengers//5) for _ in G.nodes]
    elif scenario == "Rush Hour":
        node_load = [random.randint(num_passengers//3, num_passengers//2) for _ in G.nodes]
    elif scenario == "Event":
        node_load = [random.randint(0, num_passengers) for _ in G.nodes]

    # Draw network
    fig, ax = plt.subplots(figsize=(6,4))
    nx.draw(G, pos, with_labels=True, node_size=600,
            node_color=node_load, cmap=plt.cm.Reds, ax=ax)
    edge_labels = nx.get_edge_attributes(G, 'line')
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, ax=ax)

    # Display figure in Streamlit
    placeholder.pyplot(fig)
    time.sleep(0.5)  # pause to simulate dynamic updates

st.success("Demo finished!")
