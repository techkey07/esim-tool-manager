# eSim Automated Tool Manager

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![GUI: CustomTkinter](https://img.shields.io/badge/GUI-CustomTkinter-blueviolet.svg)](https://customtkinter.tomschimansky.com/)
[![Tests: Pytest](https://img.shields.io/badge/tests-pytest-green.svg)](https://pytest.org/)

An automated, beginner-friendly, centralized desktop application designed to streamline the installation, configuration, dependency checking, compatibility verification, updating, and repair of external EDA toolchains required by **eSim** (FOSSEE, IIT Bombay).

---

## 1. Problem Statement

eSim is an open-source Electronic Design Automation (EDA) tool used for circuit design, schematic capture, simulation, and PCB layout. It integrates external open-source engines and suites such as:
- **Ngspice**: Circuit simulation engine (analog, digital, mixed-signal).
- **KiCad**: Schematic capture and PCB layout editor.
- **GHDL**: VHDL digital simulator (NGHDL co-simulation).
- **Verilator**: Verilog / SystemVerilog simulator.
- **OpenModelica**: Modelica compiler for OSPIC subcircuit modeling.

Beginners frequently face major friction when setting up eSim:
- Difficulty identifying missing external tools or conflicting library versions.
- Cryptic terminal error messages and Python stack traces.
- Misconfigured `PATH` environment variables where tools are installed but unreachable.
- Unintentional upgrades that break compatibility with eSim's netlist converters and symbol libraries.
- Tedious manual installation processes across differing operating systems.

**eSim Automated Tool Manager** eliminates these obstacles with a centralized, modern interface, automated diagnostics, one-click repairs, and strict compatibility validation.

---

## 2. Core Features

### ⚡ Feature 1: One-Click System Scan
- Prominent **"Scan My System"** diagnostic button on the main dashboard.
- Non-destructive, background-threaded examination of:
  1. Operating system type, version, distribution, and architecture.
  2. Package manager availability (`winget` on Windows; `apt`, `dnf`, `pacman` on Linux).
  3. Installed external EDA tools (Ngspice, KiCad, GHDL, Verilator, OpenModelica).
  4. Version parsing and verification against the active eSim release matrix.
  5. Python library prerequisites (`numpy`, `scipy`, `matplotlib`, `requests`, `packaging`).
  6. Configuration errors, executable paths, and system `PATH` accessibility.
- Calculates an objective **System Readiness Score** (percentage of required components fully verified). *Unknown compatibility is never treated as confirmed compatibility.*
- Generates comprehensive diagnostic reports exportable as `.txt` or `.json`.

### 💡 Feature 2: Beginner-Friendly Error Explanation System
- Never leaves the user stranded with raw exceptions or exit codes.
- Centralized `ErrorExplainer` translates all common failures into 4 structured sections:
  1. **What happened?** (Plain-language description)
  2. **Why might it have happened?** (Root causes explained simply)
  3. **How can you fix it?** (Actionable steps)
  4. **What action can the application perform?** (One-click resolution options)
- Expandable technical details section reserved for advanced debugging.

### 🛠 Feature 3: Automatic Repair System
- Proactively detects configuration and path anomalies:
  - Ngspice or KiCad installed in standard system folders but missing from `PATH` or settings.
  - Broken custom paths pointing to deleted or moved binaries.
  - Missing or outdated Python packages.
  - Corrupted or invalid JSON configuration files.
- **Safe 8-Step Repair Workflow**:
  `Detect` → `Explain` → `Suggest` → `Preview Changes` → `User Confirmation` → `Execute (Auto-Backup)` → `Verify` → `Log Result`.
- Strict safety rules: Never overwrites configuration files without creating timestamped backups; never deletes existing software; always re-verifies post-repair.

### 🛡 Feature 4: Compatibility Protection
- Enforces strict compatibility rules against verified eSim releases (`eSim v2.4`, `eSim v2.3`, `eSim v2.2`).
- Distinguishes between statuses:
  - **Recommended**: Verified reference release bundled with eSim (e.g., KiCad 6.0.11 and Ngspice 42 for eSim 2.4).
  - **Compatible**: Within tested functional range.
  - **Warning**: Newer/older than recommended; works but minor syntax or UI variations may exist.
  - **Incompatible**: Outside supported boundaries (blocks destructive updates).
  - **Unknown**: Unverified versions; application avoids making unsupported claims.
- Never compares version strings alphabetically (strictly adheres to semantic versioning).

### 🔄 Feature 5: Tool & Update Management
- Install missing tools via native package managers (`winget` on Windows, `apt`/`dnf`/`pacman` on Linux) or official verified standalone archives.
- Pre-installation validation checks network reachability, write permissions, and disk space.
- Post-installation verification ensures tools actually launch and output valid version identifiers.
- Dry Run Mode: Preview commands without executing live changes.

---

## 3. Technology Stack

- **Language**: Python 3.8+ (PEP 8 compliant, fully type-annotated).
- **GUI Framework**: [CustomTkinter](https://customtkinter.tomschimansky.com/) styled with the **Phantom Design System** (*"lavender candy shop at dusk"*, pill capsule geometry with 100px radii, whisper-weight typography, Periwinkle ghost accents, and pastel candy highlights).
- **Subprocess**: Safe execution via `run_command` with timeouts, argument lists (no arbitrary `shell=True`), and permission detection.
- **Version Handling**: `packaging.version` for semantic versioning.
- **Network & Downloads**: `requests` with chunked streaming and progress callbacks.
- **Storage & State**: JSON format with automated timestamped file backups.
- **Testing**: `pytest` automated test suite with mocking of system commands.

---

## 4. Project Architecture

```
esim-tool-manager/
│
├── main.py                       # Application entry point (CLI and GUI)
├── requirements.txt              # Application dependencies
├── README.md                     # Documentation and user manual
├── DESIGN.md                     # Architectural design and workflows
├── CHANGELOG.md                  # Release notes and history
├── .gitignore                    # Git exclusion rules
├── run.bat                       # Windows one-click launcher
├── Launch_eSim_Tool_Manager.bat  # Direct desktop runner
│
├── config/
│   ├── tools.json                # Tool definitions, executables, search paths
│   ├── compatibility.json        # Compatibility matrix for eSim v2.4, v2.3, v2.2
│   ├── settings.json             # User preferences and custom paths
│   └── backups/                  # Automated configuration backups (.gitkeep)
│
├── core/
│   ├── __init__.py               # Core package metadata and version
│   ├── os_detector.py            # OS, architecture, package manager detection
│   ├── tool_detector.py          # Executable probing and version retrieval
│   ├── version_manager.py        # Semantic comparison and version history
│   ├── dependency_checker.py     # Python libraries and system prerequisites
│   ├── system_scanner.py         # One-click scan engine & readiness scoring
│   ├── installation_manager.py   # Pre/post verification & install orchestration
│   ├── update_manager.py         # Safe update qualification & rollback guidance
│   ├── compatibility_checker.py  # Matrix validator & protection guardrails
│   ├── repair_manager.py         # 8-step safe diagnostic & repair engine
│   ├── configuration_manager.py  # Settings, path validator, auto-backups
│   ├── error_explainer.py        # Central beginner-friendly error translator
│   └── logger.py                 # Thread-safe logging to logs/esim_manager.log
│
├── installers/
│   ├── base_installer.py         # Abstract installer interface & validation
│   ├── windows_installer.py      # Winget & standalone archive extraction
│   └── linux_installer.py        # APT, DNF, and Pacman package automation
│
├── gui/
│   ├── __init__.py
│   ├── theme.py                  # Stripe design tokens, palette & 4px radii
│   ├── main_window.py            # Horizontal top navigation & view coordinator
│   ├── dashboard.py              # Animated dashboard with count-up & radar dot
│   ├── tool_management.py       # Tool cards, install/update/locate triggers
│   ├── dependency_view.py        # Python package status chips & batch installs
│   ├── repair_center.py          # Diagnostic issue cards & safe 1-click fixes
│   ├── compatibility_view.py     # Matrix viewer & protection rules
│   ├── configuration_view.py    # Paths editor, theme toggle, backup restorer
│   └── log_view.py               # Real-time logs & TXT/JSON report export
│
├── utils/
│   ├── command_runner.py         # Safe subprocess runner with timeout & dry-run
│   ├── version_utils.py          # Regex extraction & semantic comparison
│   └── report_generator.py       # TXT and JSON report formatting
│
├── logs/
│   └── .gitkeep                  # Preserved runtime log directory
│
├── tests/
│   ├── test_os_detector.py
│   ├── test_tool_detector.py
│   ├── test_version_manager.py
│   ├── test_dependency_checker.py
│   ├── test_system_scanner.py
│   ├── test_compatibility_checker.py
│   ├── test_repair_manager.py
│   ├── test_error_explainer.py
│   ├── test_config_manager.py
│   ├── test_installers.py
│   └── test_gui_responsiveness.py
│
└── screenshots/
    └── README.md                 # Screenshot catalogue & presentation guide
```

---

## 5. Installation & Setup

### Prerequisites
- Python 3.8 or higher.
- Windows 10/11 (64-bit) OR Linux (Ubuntu/Debian 20.04+, Fedora 36+, Arch Linux).

### Steps
1. Clone or download the repository into your workspace:
   ```bash
   cd eSim
   ```

2. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```

---

## 6. Execution Instructions

### A. Quick Start on Windows (One-Click)
Double-click `run.bat` or `Launch_eSim_Tool_Manager.bat` in the project root, or execute:
```cmd
run.bat
```
This automatically selects the local portable Python environment or system Python.

### B. Launch Desktop GUI (Recommended)
Run the application directly using Python:
```bash
python main.py
```
*(Alternatively: `python -m esim_tool_manager.main`)*

**Stripe Ledger UI Experience**:
- **Horizontal Top Navigation Bar**: Access `Dashboard`, `Tool Manager`, `Dependencies`, `Repair Center`, `Compatibility`, `Activity Logs`, and `Preferences` along the top header.
- **Dynamic Micro-Interactions**: Real-time ease-out numeric count-up animation on statistics, live pulsing radar status dot during background auditing, and smooth progress bar interpolation.
- **Financial Instrument Ledger Style**: Crisp 4px squared geometry, zero heavy drop shadows, hairline dividers, whisper-weight typography, and high-contrast status pills.

### C. Command-Line Diagnostics (Headless Mode)
Run a non-destructive terminal environment scan:
```bash
python main.py --scan
```

Output scan results formatted as JSON:
```bash
python main.py --scan --json
```

Preview live commands in Dry Run mode:
```bash
python main.py --scan --dry-run
```

Diagnose and apply safe automated repairs directly from terminal:
```bash
python main.py --repair-all
```

Check application version:
```bash
python main.py --version
```

---

## 7. Application Screenshots

Application screenshots are organized in the [`screenshots/`](screenshots/) directory:

| Section | Description | File Reference |
| :--- | :--- | :--- |
| **System Dashboard** | Readiness score gauge, one-click scan hero card, pulsing radar telemetry | `screenshots/01_dashboard.png` |
| **Tool Manager** | External EDA engines (Ngspice, KiCad, GHDL, Verilator), status chips, path config | `screenshots/02_tool_management.png` |
| **Dependency Checker** | Python package status list (`numpy`, `scipy`, `matplotlib`, etc.), batch install | `screenshots/03_dependency_checker.png` |
| **Repair Center** | Safe automated remediation suggestions, proposed changes diff, user confirmation | `screenshots/04_repair_center.png` |
| **Compatibility Matrix** | Cross-version eSim release matrix (`v2.4`, `v2.3`, `v2.2`), tested ranges | `screenshots/05_compatibility_matrix.png` |
| **Activity Logs** | Real-time audit log terminal with TXT and JSON report export triggers | `screenshots/06_activity_logs.png` |
| **Preferences** | Target release selection, theme toggle (Light/Dark), dry-run mode, backup restore | `screenshots/07_preferences.png` |

---

## 8. Automated Testing

All major subsystems include comprehensive unit and integration tests.

Run test suite:
```bash
python -m pytest tests -v
```

### Test Coverage Highlights:
- **Operating System Detection**: Current machine inspection, mocked Ubuntu, mocked Windows.
- **Version Comparison**: Semantic validation (ensuring `"42" > "5"`, `"10" > "2"`), regex parsing, dirty string cleaning.
- **Compatibility Matrix**: Ngspice 42 recommended, Ngspice 40 warning, Ngspice 26 incompatible for eSim 2.4.
- **Dependency Checking**: Installed package verification, missing package detection, version constraints.
- **One-Click Scanner**: Multi-stage progress tracking, readiness score calculation (verifying unknown is not treated as compatible).
- **Error Explanations**: Mapping of missing executables, permission denials, and version conflicts.
- **Safe Repairs**: Multi-step proposals, mandatory user confirmation, automated backups, and post-verification.
- **Installers**: Pre-installation disk and network checks, Winget mocking, APT mocking, verification after completion.
- **GUI Responsiveness**: Lifecycle creation, navigation switching, report modal display, and clean teardown.

---

## 9. Known Limitations & Future Work

- **Multi-User Environments**: On Linux systems lacking graphical sudo (`pkexec`), terminal execution (`sudo apt-get install ...`) is required for root-level package management. The application detects this and provides the exact terminal command to copy-paste.
- **Third-Party Package Names**: Some Linux distributions may package GHDL or Verilator under varying repository names or PPA sources.
- **Future Enhancements**: Direct integration with FOSSEE's custom eSim cloud symbol repository and automatic KiCad plugin registration.
