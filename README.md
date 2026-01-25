# aurai
AURAI – AI-Driven Transit Optimization Simulator

AURAI is an interactive transit simulation that models a large urban subway system and uses reinforcement learning to optimize train frequencies based on passenger demand, congestion, and operating cost. The project combines graph theory, simulation modeling, and real-time visualization.

Features

Large-scale subway network modeled as a graph of stations and connections

Real-time passenger flow simulation with time-of-day demand patterns

Live metrics including congestion, cost, and customer satisfaction

Reinforcement learning agent that dynamically adjusts train frequencies

Optional AI-generated daily performance summaries

Interactive graphical interface for visualization and control

Tech Stack

Language:

Python 3

Libraries:

pygame (graphics, UI, and real-time interaction)

networkx (graph modeling and routing)

numpy (numerical operations and calculations)

Concepts:

Graph theory

Reinforcement learning (Q-learning)

Simulation modeling

AI-assisted decision making

Installation

Requirements:

Python 3.9 or newer

pip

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



NEW ONE:

AURAI – AI-Driven Transit Optimization Simulator

AURAI is an interactive transit simulation environment that models a large urban subway network and uses reinforcement learning to optimize train frequencies based on passenger demand, congestion, and operating cost. The system visualizes real-time network performance and allows both manual control and AI-driven decision making.

Features

🗺️ Large-scale subway network modeled as a graph (stations + connections)

🚆 Real-time passenger flow simulation with rush hour demand patterns

📊 Live performance metrics (customer satisfaction, congestion, cost)

🤖 Reinforcement Learning agent that dynamically adjusts train frequencies

🧠 Optional LLM-generated daily performance reports

🎮 Interactive UI built with Pygame (sliders, tabs, overlays, analytics)

📈 Visual heatmaps and performance graphs

Tech Stack

Language: Python 3

Libraries:

pygame – rendering, UI, and real-time interaction

networkx – graph modeling and shortest-path routing

numpy – numerical operations and curve drawing

requests (optional) – AI report API calls

Concepts & Methods:

Graph theory

Reinforcement Learning (Q-Learning)

Simulation modeling

Human-in-the-loop AI control

Installation
Requirements

Python 3.9+

pip

Install dependencies
pip install pygame networkx numpy requests


If requests is not installed, AI report generation will run in simulation mode.

How to Run
python app.py


The application will automatically scale to your screen resolution.

How the Simulation Works

The subway system is represented as a graph, where:

Nodes = stations

Edges = track segments

Passengers are spawned dynamically based on:

Time of day (morning rush, midday, evening rush, off-peak)

Directional bias (inbound/outbound commuter flows)

Passengers travel using shortest paths through the network.

Each edge tracks:

Passenger load

Train count

Capacity

Congestion ratio

AI Agent (Reinforcement Learning)

The AI uses Q-Learning to decide whether to:

Add or remove trains on specific subway lines

Hold current service levels

State includes:

Time period (morning, midday, evening, off-peak)

Congestion levels on major lines

Reward function balances:

Customer satisfaction

Cost efficiency

A slider allows live adjustment between:

💰 Cost-focused optimization

😊 Satisfaction-focused optimization

AI Reports

At the end of each simulated day:

An AI agent generates a short performance summary

Reports can be:

Generated via an external LLM API

Simulated locally if the API is unavailable

UI & Controls

Dashboard Tab

Live satisfaction and cost graphs

Network heatmap visualization

AI Agent Tab

Enable/disable AI control

Optimization balance slider

Action logs and analytics overlay

Settings Tab

Passenger volume

Time scale

Train capacity

Overlays

AI strategy analytics

Daily performance reports

Notes & Limitations

This is a simulation, not a real-world transit planner

Passenger behavior is probabilistic and simplified

Reinforcement learning improves gradually over time

Designed primarily for experimentation, visualization, and learning
