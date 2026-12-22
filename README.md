<p align="center" style="background: rgba(0,0,0,0.6); border-radius: 10px; padding: 20px; padding-bottom: 0;">
  <img 
    src="https://github.com/NCJ-Hackademia/Assets/blob/main/Hackademia-Logo%20(1).png?raw=true" 
    alt="Hackademia Logo" 
    height="70"
  >
</p>

# Hackademia 2025 – MAHAKUMBH

Welcome to the official repository for **Hackademia 2025 – MAHAKUMBH**, part of the national-level hackathon hosted by **National College Jayanagar**.  

We’re committed to the hackathon values of **innovation, integrity, and collaboration** — no early commits before the official start, regular and transparent progress updates, and adherence to all rules and guidelines.  

---

## **Team Information**
- **Team Name:** MAHAKUMBH  
- **Team Captain (GitHub):** [@prakharjain1509](https://github.com/prakharjain1509)  
- **Repository Name:** 35-MAHAKUMBH  

---

## **Rules & Guidelines**
1. **No early commits** before official start time.  
2. **Commit regularly** to track progress.  
3. Follow all instructions from **event heads & judges**.  
4. **AI-generated code limit** → Code must be **less than 60% AI-generated**. Exceeding this limit will lead to disqualification.  

---

## **Hackathon Timeline**
- **23rd Aug 2025 – 8:00 PM** → First Checkpoint  
- **24th Aug 2025 – 7:00 AM** → Second Checkpoint  
- **24th Aug 2025 – 11:00 AM to 11:30 AM** → Final Submission  
- **24th Aug 2025 – Post Submission** → Presentations  

---

# 🛁 SkySweep – Autonomous Search and Rescue Drone System

> **SkySweep** is the working name of this project (originally the Hackademia 2025 team entry *MAHAKUMBH*). Image and clone links below still point to the original team repository.

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/downloads/)
[![PyBullet](https://img.shields.io/badge/simulation-PyBullet-red)](https://pybullet.org)
[![Stable Baselines3](https://img.shields.io/badge/RL-StableBaselines3-orange)](https://stable-baselines3.readthedocs.io/)

## 🗃️ Project Workflow

![Flowchart](https://github.com/NCJ-Hackademia/35-MAHAKUMBH/blob/main/RL_TRAINING/assets/flowchart.jpeg)

## 🏗️ System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Drone D1      │    │   Drone D2      │    │   Drone D3      │
│  (Laptop 1)     │    │  (Laptop 2)     │    │  (Laptop 3)     │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │
                    ┌─────────────▼─────────────┐
                    │    Multi-Drone Server     │
                    │      (Laptop 4)           │
                    │                           │
                    │ • WebSocket Hub           │
                    │ • Position Coordination   │
                    │ • Human Detection Logic   │
                    │ • Region Management       │
                    └─────────────┬─────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │    Admin Dashboard        │
                    │      (Laptop 4)           │
                    │                           │
                    │ • Real-time Monitoring    │
                    │ • World Map View          │
                    │ • Drone Status Tracking   │
                    │ • Human Discovery Log     │
                    └───────────────────────────┘
```

This project implements an autonomous multi-drone system for search and rescue operations using reinforcement learning (RL). The system trains drone swarms to efficiently search areas, detect victims, and optimize rescue routes while maintaining stable flight patterns. The project consists of:

![Multi Drone Training](https://github.com/NCJ-Hackademia/35-MAHAKUMBH/blob/main/RL_TRAINING/assets/multi.png)

- Browser-based **drone simulation views** (`3D-Simulation`) and two React dashboards (`Drone-Recognition-Dashboard`, `RL_Training_FrontendReport`)
- **Reinforcement learning** models to optimize drone search efficiency
- **Simulation-based training** with PyBullet for drone behavior learning
- **Autonomous victim detection** and rescue path optimization

## Architecture (code-level view)

The diagram below is derived from the code as it is today (the flowchart image above is the original hackathon version).

```mermaid
flowchart LR
    subgraph rl["RL_TRAINING (PyBullet + Stable-Baselines3)"]
        env["SearchDroneEnv<br/>singleDrone_final.py"]
        ppo["PPO train()<br/>CustomFeatureExtractor"]
        ckpt[("drone_models/*.zip<br/>PPO checkpoints")]
        logs[("drone_logs/<br/>TensorBoard")]
        utils["rl_utils.load_policy"]
        evalpy["evaluate.py<br/>Stationary, Random,<br/>Lawnmower, Trained"]
        evalres[("results/eval.json")]
        multi["MultiDroneEnv + DroneSwarm<br/>fourDrones_final.py"]
        env --> ppo
        ppo --> ckpt
        ppo --> logs
        ckpt --> utils
        utils --> evalpy
        env --> evalpy
        evalpy --> evalres
    end
    subgraph sim["3D-Simulation"]
        client["Drone browser clients<br/>multi_drone_client.html + index.js<br/>(Three.js)"]
        server["multi_drone_server.py<br/>WebSocket hub, port 8765"]
        admin["admin_dashboard.html<br/>world map and discovery log"]
        mailer["human_detection_email.py<br/>HumanDetectionEmailer"]
        backend["backend.py<br/>standalone WS demo, localhost 8765<br/>YOLO and audio on test_data"]
        client -->|"register, pos"| server
        server -->|"init, positions, humans_detected"| client
        server -->|"world state"| admin
        server -->|"on human in FOV"| mailer
    end
    smtp["SMTP server"]
    env_vars[".env: DRONE_EMAIL_*"]
    react1["Drone-Recognition-Dashboard<br/>React + Vite"]
    react2["RL_Training_FrontendReport<br/>React training dashboard"]
    mailer --> smtp
    multi --> smtp
    env_vars -.-> mailer
    env_vars -.-> multi
```

- **PyBullet env / PPO / checkpoints:** `RL_TRAINING/singleDrone_final.py` (`SearchDroneEnv`, `train()`), `RL_TRAINING/drone_models/`, `RL_TRAINING/drone_logs/`.
- **Evaluation and baselines:** `RL_TRAINING/evaluate.py`, `RL_TRAINING/rl_utils.py`, `RL_TRAINING/results/eval.json`.
- **Four-drone variant and mission email monitor:** `RL_TRAINING/fourDrones_final.py`.
- **Multi-drone WebSocket server (port 8765), browser clients, admin view:** `3D-Simulation/multi_drone_server.py`, `multi_drone_client.html`, `index.js`, `admin_dashboard.html`.
- **Alert email (credentials from environment variables, see `.env.example`):** `3D-Simulation/human_detection_email.py`.
- **React dashboards:** `Drone-Recognition-Dashboard/src/App.jsx` and `RL_Training_FrontendReport/src/dash.js`. Neither opens a WebSocket or fetches from the server in the current code; they are not connected to the simulation or the RL training run. `RL_Training_FrontendReport` generates its training data in the browser.
- **Two WebSocket servers, same port:** `3D-Simulation/backend.py` is a separate demo WebSocket server on `localhost:8765`, and `3D-Simulation/multi_drone_server.py` listens on the same port 8765. Do not run both at once.

## 🔍 Key Features

- **Autonomous Drone Operations**: Drones navigate and search independently
- **Multi-sensor Integration**: Uses position, IMU, and FOV data
- **Victim Detection & Rescue Planning**: AI-driven decision-making for optimal rescue routes
- **Dashboards**: React dashboards for drone recognition and RL training metrics (standalone; see Architecture above)
- **Reinforcement Learning**: PPO-based training for optimized navigation

![RL Dashboard](https://github.com/NCJ-Hackademia/35-MAHAKUMBH/blob/main/RL_TRAINING/assets/frontend.png)

## 👩‍💻 System Components

### 1. **Drone-Recognition-Dashboard**
A React and Vite dashboard (standalone; it does not connect to a server).

### 2. **3D-Simulation**
A Three.js browser simulation with a Python WebSocket server (`multi_drone_server.py`) for multi-drone coordination, plus a separate demo server (`backend.py`).

### 3. **RL_TRAINING**
Trains drones using PPO with PyBullet simulation.

### 4. **RL_Training_FrontendReport**
A React dashboard for RL training metrics; its data is generated in the browser, not read from the training run.

---

## 🛠️ Setup & Installation

### 1. Clone the repository
```bash
git clone https://github.com/NCJ-Hackademia/35-MAHAKUMBH.git
cd 35-MAHAKUMBH
```

### 2. Backend Setup (3D-Simulation)
```bash
cd 3D-Simulation
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements_multi_drone.txt
python backend.py   # standalone demo WebSocket server on localhost:8765 (the multi-drone server, multi_drone_server.py, uses the same port - do not run both)
```

### 3. Frontend Setup (Drone-Recognition-Dashboard)
```bash
cd ../Drone-Recognition-Dashboard
npm install
npm run dev
```
Navigate to `http://localhost:5173` to view the UI.

### 4. Running the Basic UI (Static Page)
To serve the Simulation UI:
```bash
cd ../3D-Simulation
python3 -m http.server 3000
python3 setup_multi_drone.py
```

---
![Basic UI](https://github.com/NCJ-Hackademia/35-MAHAKUMBH/blob/main/RL_TRAINING/assets/frontend_drone.png)

## 🚀 Running the RL Simulation

### 1. Setup the RL Environment
```bash
cd ../RL_TRAINING
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start RL Training & Simulation
```bash
# Run the single drone simulation with FOV visualization
python singleDroneWithFOV.py

# Optimized single drone simulation
python singleDrone_final.py

# Multi-drone simulation
python fourDrones_final.py
```

### 3. Start RL Dashboard
```bash
cd RL_Training_FrontendReport
npm install
npm start
```
Navigate to `http://localhost:3000` to view training metrics.

---

## 📊 Performance Metrics

- **Search Efficiency**: Evaluates coverage per unit time
- **Victim Detection Rate**: Measures success in locating victims
- **Revisit Rate**: Tracks unnecessary redundant searches
- **Flight Stability**: Ensures stable drone movement during searches

## 💌 Email Notification System

Mission progress updates are automatically sent via email:
- Search coverage statistics
- Victim detection details
- Optimized rescue paths

---





