# Architectural Design Document: eSim Automated Tool Manager

## 1. System Overview

The **eSim Automated Tool Manager** is architected to decouple desktop presentation (CustomTkinter GUI and headless CLI) from low-level operating system inspections, package installers, and compatibility verification logic.

The architecture emphasizes:
1. **Modularity**: Every major feature (scanning, tool probing, version comparison, repair, installation) exists as an independent, testable module with clean dependency injection.
2. **Safety & Non-Destructive Operation**: Diagnostics and scans never modify system state. Any repair or configuration modification requires user confirmation and creates automated timestamped backups beforehand.
3. **Responsive Execution**: Lengthy system commands, downloads, and package installations run asynchronously in background threads, communicating state via thread-safe callbacks (`widget.after(...)`).

---

## 2. Layered Architecture

```mermaid
graph TD
    subgraph Presentation_Layer ["Presentation Layer"]
        GUI["CustomTkinter Desktop GUI<br/>(Dashboard, Tools, Dependencies, Repair, Compatibility, Logs, Settings)"]
        CLI["Command-Line Interface<br/>(Headless --scan, --json, --repair-all)"]
    end

    subgraph Core_Business_Logic ["Core Engine Layer"]
        Scanner["SystemScanner<br/>(One-Click Diagnostic & Readiness Score)"]
        Repair["RepairManager<br/>(8-Step Safe Repair Workflow)"]
        Compat["CompatibilityChecker<br/>(Release Matrix & Protection)"]
        ToolDet["ToolDetector<br/>(Executable Probing & Path Resolution)"]
        DepCheck["DependencyChecker<br/>(Python Packages & System Libs)"]
        VerMgr["VersionManager<br/>(Semantic Comparisons & History)"]
        InstallMgr["InstallationManager<br/>(Pre/Post Verification & Logging)"]
        UpdateMgr["UpdateManager<br/>(Guarded Updates & Rollback)"]
        ErrExp["ErrorExplainer<br/>(Central 4-Part Plain English Translator)"]
        CfgMgr["ConfigurationManager<br/>(JSON Storage & Automated Backups)"]
    end

    subgraph Platform_Installers ["Platform Installers Layer"]
        BaseInst["BaseInstaller (Validation & Network Check)"]
        WinInst["WindowsInstaller (Winget & Standalone Archive)"]
        LinInst["LinuxInstaller (APT, DNF, Pacman)"]
    end

    subgraph OS_Subprocess_Layer ["Operating System & Subprocess Layer"]
        CmdRunner["CommandRunner (Safe Subprocess, Timeouts, Dry-Run)"]
        OSDet["OSDetector (Windows / Linux / Arch / Distro)"]
    end

    GUI --> Scanner
    GUI --> Repair
    GUI --> InstallMgr
    GUI --> UpdateMgr
    CLI --> Scanner
    CLI --> Repair

    Scanner --> ToolDet
    Scanner --> DepCheck
    Scanner --> Compat
    Scanner --> Repair

    Repair --> ToolDet
    Repair --> DepCheck
    Repair --> CfgMgr

    InstallMgr --> BaseInst
    BaseInst --> WinInst
    BaseInst --> LinInst
    WinInst --> CmdRunner
    LinInst --> CmdRunner

    ToolDet --> CmdRunner
    ToolDet --> Compat
    Compat --> CfgMgr
    CfgMgr --> OSDet
```

---

## 3. Workflow Diagrams

### 3.1 One-Click System Scanning Workflow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant GUI as Dashboard GUI
    participant Thread as Background Thread
    participant Scanner as SystemScanner
    participant Detectors as OS / Tool / Dep Checkers
    participant Compat as CompatibilityChecker
    participant Report as ScanReport

    User->>GUI: Click "⚡ Scan My System"
    GUI->>Thread: Launch scan in daemon thread
    GUI->>GUI: Set progress bar = 0%, disable scan button
    Thread->>Scanner: scan(progress_callback)
    Scanner->>Detectors: 1. Detect OS, distro, architecture, pkg manager (10%)
    Scanner->>Detectors: 2. Probe Ngspice, KiCad, GHDL, Verilator executables (30%)
    Scanner->>Compat: 3. Evaluate version compatibility against target release (55%)
    Scanner->>Detectors: 4. Query installed Python dependencies (75%)
    Scanner->>Scanner: 5. Diagnose repairable problems (90%)
    Scanner->>Scanner: 6. Calculate objective System Readiness Score
    Scanner->>Report: Instantiate ScanReport
    Thread-->>GUI: thread-safe callback with ScanReport
    GUI->>GUI: Update readiness gauge, cards, issues list, enable "⚡ Scan Again"
    User->>GUI: View results or click "View Full Report"
```

---

### 3.2 8-Step Automatic Repair Workflow

```mermaid
flowchart TD
    Step1["Step 1: Detect Problem<br/>(Misconfigured path, missing package, invalid setting)"] --> Step2["Step 2: Explain Problem<br/>(Plain-language diagnosis for beginners)"]
    Step2 --> Step3["Step 3: Suggest Solution<br/>(Actionable corrective procedure)"]
    Step3 --> Step4["Step 4: Show Changes Preview<br/>(Explicit diff of settings/commands)"]
    Step4 --> Step5{"Step 5: User Confirmation?<br/>(Modal dialog requiring explicit user approval)"}
    Step5 -- No --> Abort["Repair Aborted Safely<br/>(No changes applied)"]
    Step5 -- Yes --> Step6["Step 6: Execute with Automated Backup<br/>(Creates timestamped backup of config file before modifying)"]
    Step6 --> Step7["Step 7: Verify Repair<br/>(Re-probes tool or dependency to ensure valid state)"]
    Step7 --> Step8["Step 8: Log Result & History<br/>(Updates repair_history.json and notifies user)"]
```

---

### 3.3 Compatibility Protection Workflow

```mermaid
flowchart TD
    Candidate["Tool Version Candidate<br/>(Detected or Target Update Version)"] --> Parse["Semantic Version Parsing<br/>(packaging.version.parse)"]
    Parse --> MatrixCheck{"Lookup Compatibility Matrix<br/>(Selected eSim Release e.g. v2.4)"}
    
    MatrixCheck -- Exact Match --> Rec["RECOMMENDED Status<br/>(Verified reference release bundled with eSim)"]
    MatrixCheck -- In Supported Range --> Comp["COMPATIBLE / WARNING Status<br/>(Functional; minor syntax or library variations noted)"]
    MatrixCheck -- Below Min or Above Max --> Incompat["INCOMPATIBLE Status<br/>(Blocks update by default; prevents eSim parser crashes)"]
    MatrixCheck -- No Verified Data --> Unknown["UNKNOWN Status<br/>(Avoids false claims; warns user to exercise caution)"]

    Incompat --> Guard{"Allow Override?"}
    Guard -- No --> Block["Installation / Update Blocked Safely"]
    Guard -- Yes (Confirmed by User) --> ProceedWarning["Proceed with Caution Warning"]
```

---

## 4. Security Decisions

1. **Subprocess Safety**:
   - `command_runner.py` executes system processes without `shell=True` by default. Arguments are passed as explicit tokenized lists (`["winget", "install", ...]`) to prevent arbitrary shell injection.
   - Every subprocess call is strictly guarded by an execution timeout (10s to 300s depending on operation). Hanging background tasks or blocked inputs cannot freeze the application.

2. **Privilege Awareness & Elevation Control**:
   - The application checks for administrative or root privileges (`is_admin_or_root()`).
   - Privileged operations on Linux (e.g. `apt-get install`) leverage standard graphical privilege escalators (`pkexec`) or provide copy-paste terminal commands rather than running dangerous commands blindly.

3. **Mandatory Configuration Backups**:
   - Prior to modifying `settings.json`, `tools.json`, or applying automated repairs, a timestamped copy is persisted into `config/backups/`.
   - In case of corruption, `ConfigurationManager` safely reverts to verified default settings.

4. **Compatibility Protection Over Blind Upgrades**:
   - Many EDA tools introduce syntax changes in newer versions (e.g. KiCad 7/8 schematic format changes vs KiCad 6; Ngspice OSDI extensions).
   - The manager explicitly blocks or flags untested updates to prevent breaking working eSim project files.

---

## 5. System Readiness Score Formula

$$\text{Readiness Score} = \left(\frac{\sum \text{Score}_{\text{Tools}} + \sum \text{Score}_{\text{PythonDeps}}}{N_{\text{Tools}} + N_{\text{PythonDeps}}}\right) \times 100\%$$

Where:
- Verified `Recommended` or `Compatible` tool = `1.0`
- Functional tool with `Warning` status = `0.75`
- `Incompatible`, `Missing`, or `Unknown` tool = `0.0`
- Fully installed `PythonDependency` = `1.0`
- Missing or outdated dependency = `0.0`

*Crucially: Unknown compatibility is never treated as confirmed compatibility.*

---

## 6. UI/UX Design System: Stripe Financial-Instrument Ledger

### Architecture & Philosophy: *"indigo-ink ledger on frosted glass"*
The visual language mirrors high-density, precise financial terminals and developer ledgers:
- **Top Horizontal Navigation Bar**: Replaces legacy sidebars with a full-width header bar (`#ffffff`, 70px) and a hairline 1px Frost (`#e5edf5`) divider. Navigation options (`Dashboard`, `Tool Manager`, `Dependencies`, `Repair Center`, `Compatibility`, `Activity Logs`, `Preferences`) are arranged horizontally with active Indigo Ink highlights.
- **Color Hierarchy**:
  - `Indigo Ink` (`#533afd`): Primary CTA action color, selected navigation states, active telemetry.
  - `Midnight Ink` (`#061b31`): Deep near-black heading and primary body text with cool blue undertones.
  - `Slate` (`#64748d`): Secondary text, labels, and tags.
  - `Frost` (`#e5edf5`): 1px hairline division borders and button hover backgrounds.
  - `Periwinkle Wash` (`#e8e9ff`): Subtle violet surface for highlighted badges and selected tabs.
- **Zero Drop-Shadows**: Depth is created entirely through subtle background tint transitions (`#ffffff` $\rightarrow$ `#f8fafd` $\rightarrow$ `#e5edf5` $\rightarrow$ `#e8e9ff`).
- **Geometry**: Strict $4\text{px}$ squared corners (`RADIUS_BUTTON = 4`, `RADIUS_CARD = 4`, `RADIUS_INPUT = 4`) and hairline pill tags (`RADIUS_TAG = 9999`).
- **Dynamic Animations & Micro-Interactions**:
  1. *Numeric Count-Up Animation*: Ease-out quadratic interpolation smoothly animates readiness score ($0.0\% \rightarrow X.X\%$) and counters over $440\text{ms}$.
  2. *Live Pulsing Radar Dot*: Status indicator pulses smoothly across Indigo and Periwinkle color ramps during active system scans.
  3. *Interpolated Progress Smoothing*: Progress bar interpolates continuously toward targets without abrupt stepping.
  4. *Responsive View Transitions*: Fast, non-blocking tab cross-fades and snappy button hover states.

