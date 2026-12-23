# Quick Start Guide: How to Run Nirvans on Any System

This guide explains how to set up and run the Nirvans AI Skill Intelligence & Learning Platform on **Windows**, **macOS**, and **Linux**.

---

## 1. Prerequisites

- **Python 3.9 or newer** (check with `python --version` or `python3 --version`).
  - *Windows*: Download from [python.org](https://www.python.org/downloads/) (ensure **"Add Python to PATH"** is checked during installation).
  - *macOS*: Install via Homebrew (`brew install python`) or python.org.
  - *Linux (Ubuntu/Debian)*: `sudo apt update && sudo apt install python3 python3-pip python3-venv`
- **No Node.js, npm, or database installation required.** The app uses built-in SQLite and native frontend assets.

---

## 2. Setup & Run Instructions

### Step 1: Open Terminal / Command Prompt
Navigate to the project directory where `run.py` and `requirements.txt` are located:

```bash
cd nirvans
```
*(or navigate directly into the folder containing `run.py`)*

---

### Step 2: Create a Python Virtual Environment (Recommended)

#### On Windows (PowerShell or Command Prompt):
```powershell
python -m venv .venv
```

#### On macOS & Linux:
```bash
python3 -m venv .venv
```

---

### Step 3: Activate the Virtual Environment

#### On Windows (PowerShell):
```powershell
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell shows an execution policy error, run: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` then retry)*

#### On Windows (Command Prompt `cmd`):
```cmd
.\.venv\Scripts\activate.bat
```

#### On macOS & Linux:
```bash
source .venv/bin/activate
```

---

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```
> **Core dependencies installed:** `Flask`, `scikit-learn`, `numpy`.

---

### Step 5: Run the Application

```bash
python run.py
```
*(On macOS/Linux, if outside virtualenv, use `python3 run.py`)*

The server will automatically:
1. Initialize the SQLite database.
2. Seed the demo workforce (72 synthetic officials across departments).
3. Start the local web server.

---

## 3. Accessing the Platform

Open your browser and navigate to:
**[http://localhost:5000](http://localhost:5000)** *(or the port displayed in your terminal)*

### Default Login Credentials:
| Role | Email / Identifier | Password |
| :--- | :--- | :--- |
| **Learner** (Senior Statistical Officer) | `learner@mospi.gov.in` | `learner123` |
| **Administrator** (Director, Statistics) | `admin@mospi.gov.in` | `admin123` |

---

## 4. Useful Commands

- **Run all automated tests (70 test cases):**
  ```bash
  python -m unittest discover -s tests -v
  ```

- **Reset and reseed demo data:**
  ```bash
  python run.py --reseed
  ```

- **Run on a custom port (e.g., 8080):**
  ```bash
  python run.py --port 8080
  ```

- **Allow access from other devices on the same local network:**
  ```bash
  python run.py --host 0.0.0.0 --port 5000
  ```

- **Stop the server:**
  Press `Ctrl + C` in the terminal.

---

## 5. Troubleshooting

- **Port already in use:** If port 5000 is occupied (e.g. by macOS AirPlay), `run.py` automatically detects and picks the next available port (e.g., 5001). Check the exact URL printed in the terminal.
- **PowerShell Script Execution Error on Windows:** Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` or simply activate with Command Prompt (`.\.venv\Scripts\activate.bat`).
- **Python command not found:** Ensure Python is added to your system PATH, or try `py` on Windows or `python3` on macOS/Linux.
