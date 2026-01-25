# aurai
AURAI – AI-Driven Transit Optimization Simulator

AURAI is an interactive transit simulation that models a large urban subway system and uses reinforcement learning to optimize train frequencies based on passenger demand, congestion, and operating cost. The project combines graph theory, simulation modeling, and real-time visualization.




Features

- Large-scale subway network modeled as a graph of stations and connections

- Real-time passenger flow simulation with time-of-day demand patterns

- Live metrics including congestion, cost, and customer satisfaction

- Reinforcement learning agent that dynamically adjusts train frequencies

- Optional AI-generated daily performance summaries

- Interactive graphical interface for visualization and control

Tech Stack

Language:

- Python 3

Libraries:

- pygame (graphics, UI, and real-time interaction)

- networkx (graph modeling and routing)

- numpy (numerical operations and calculations)

Concepts:

- Graph theory

- Reinforcement learning (Q-learning)

- Simulation modeling

- AI-assisted decision making

- Installation

Requirements:

- Python 3.9 or newer

- pip




Install dependencies:
pip install pygame networkx numpy

How to Run

Run the main application file:
python app.py

The window will automatically scale to your screen resolution.

How the Simulation Works

The subway system is represented as a graph where nodes are stations and edges are track segments. Passengers are generated dynamically based on the time of day, with higher demand during morning and evening rush hours.

Passengers travel through the network using shortest-path routing. Each connection tracks passenger load, train count, capacity, and congestion levels, which directly affect performance metrics.




AI Agent

The AI agent uses reinforcement learning to decide whether to increase, decrease, or maintain train frequency on different lines. Decisions are based on current congestion levels and time periods.

The reward function balances customer satisfaction against operating cost, and the agent improves its strategy over time.




Notes

This project is a simulation intended for experimentation and visualization. It is not designed to represent a real-world transit planning system. Passenger behavior and system dynamics are simplified for clarity and performance.