# 🎮 Match-3 Duel

![Godot](https://img.shields.io/badge/Godot-4.x-478CBF?logo=godotengine&logoColor=white)
![GDScript](https://img.shields.io/badge/GDScript-Game%20Logic-478CBF)
![Python](https://img.shields.io/badge/Python-Backend-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-AI%20Backend-009688?logo=fastapi&logoColor=white)
![Status](https://img.shields.io/badge/Status-In%20Development-orange)

## 📖 Overview

Match-3 Duel is a multiplayer turn-based puzzle
and strategy game developed using Godot Engine.

Players compete on a shared board by matching
elemental tiles to attack, defend, heal, and
activate special abilities.

The game integrates an LLM-powered AI companion
for interactive assistance and post-match analysis.

## ✨ Features

- Turn-based 1v1 multiplayer
- Shared 8×8 Match-3 board
- Elemental combat system
- Health, shield, and mana mechanics
- Real-time game state synchronization
- Interactive AI chatbot
- AI-powered post-match analysis
- Strategy assistance in practice mode (optional)
- Voice interaction (bonus)

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Game Engine | Godot 4 |
| Game Logic | GDScript |
| User Interface | Godot Control Nodes |
| Multiplayer | ENet / RPC |
| AI Backend | Python / FastAPI |
| AI Integration | LLM API |
| Communication | REST / JSON |
| Version Control | Git & GitHub |

## 🏗️ Architecture

Godot Game → AI Backend → LLM Provider

Multiplayer communication is handled through
an authoritative host architecture.

## 📁 Project Structure

- `godot-game/` — Godot game project
- `ai-backend/` — AI backend and services
- `docs/` — Project documentation
- `.github/` — GitHub templates and workflows

## 👥 Development Team

| Member | Role |
|---|---|
| Raghad sa'd aldeen  | UI/UX Designer |
| Raghad Zagha | GDScript Developer |
| Masa Atallah | Multiplayer Engineer |
| Rajaa Ayyash | AI Integration Engineer |

## 🚀 Getting Started

Setup instructions will be added after
the initial project configuration.

## 📚 Documentation

- [Game Design Document](docs/game-design.pdf)
- Game State Contract
- API Contract
- System Architecture

## 🔀 Development Workflow

- `main`: Stable releases
- `develop`: Integration branch
- `feature/ui`: UI development
- `feature/game-logic`: Core mechanics
- `feature/multiplayer`: Networking
- `feature/ai`: AI integration

All changes must be submitted through
Pull Requests.

## 🎓 Academic Project

Developed as a collaborative university
game development project.

## 📌 Project Status

Currently under active development.
