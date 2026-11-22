# Changelog

All notable changes to the **eSim Automated Tool Manager** project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.1.0] - 2026-11-23

### Changed
- **Stripe Design System Overhaul**:
  - Re-architected desktop presentation to the Stripe style reference ("indigo-ink ledger on frosted glass").
  - Replaced legacy sidebar navigation with a full-width **Horizontal Top Navigation Bar** (70px header with 1px Frost `#e5edf5` bottom divider).
  - Adopted strict **4px squared geometry** (`RADIUS_CARD = 4`, `RADIUS_BUTTON = 4`, `RADIUS_INPUT = 4`) and hairline pill tags (`RADIUS_TAG = 9999`).
  - Strict financial-instrument color palette: Pure White canvas (`#ffffff`), Mist (`#f8fafd`), Frost (`#e5edf5`), Periwinkle Wash (`#e8e9ff`), Midnight Ink (`#061b31`), Slate (`#64748d`), and Indigo Ink (`#533afd`) primary actions.
  - Eliminated heavy drop shadows in favor of subtle background tint shifts.
- **Dynamic Micro-Interactions & Animations**:
  - Real-time ease-out numeric count-up animation on Readiness Score and telemetry counters.
  - Live pulsing radar telemetry indicator dot during background environment inspections.
  - Smooth progress bar interpolation with non-blocking event-loop stepping.
  - Fast, responsive view transitions and snappy button hover effects.
- **Project Structure Reorganization**:
  - Organized project into clean, professional, GitHub-ready root layout (`core/`, `gui/`, `installers/`, `utils/`, `config/`, `tests/`, `screenshots/`).
  - Added dedicated `screenshots/` catalogue and comprehensive `.gitignore`.
  - Updated all imports and application paths to top-level modules.

## [1.0.0] - 2026-11-23

### Added
- **Phantom Design System Transformation**:
  - Implemented the Phantom style reference ("lavender candy shop at dusk").
  - Monochromatic violet palette: Aubergine (`#3c315b`), Ghost Lavender (`#e2dffe`), Periwinkle (`#ab9ff2`), Buttercream (`#ffffc4`), Blush Mist (`#ffdadc`), Mint Signal (`#2ec08b`), Paper White (`#fdfcfe`), Bone (`#f4f2f4`), Ash (`#e9e8ea`).
  - Signature pill geometry: 100px border radius across all navigation items, buttons, and status tags; 24px soft rounded cards.
  - Whisper-weight typographic treatment with the mischievous ghost mascot (`👻`) inline.
  - Alternating mixed theme rhythm: Paper White / Bone canvas bleeding into deep Aubergine hero sections.
- **One-Click System Scan**:
  - Background-threaded multi-stage diagnostic engine (`SystemScanner`).
  - Detection of OS, architecture, package managers, tools, compatibility, and Python libraries.
  - Objective **System Readiness Score** calculation (never counts unknown compatibility as verified).
  - Diagnostic export to `.txt` and `.json` formats.
- **Beginner-Friendly Error Explanation System**:
  - Centralized `ErrorExplainer` mapping common technical errors (`EXEC_NOT_FOUND`, `PERMISSION_DENIED`, `VERSION_CONFLICT`, `NETWORK_FAILED`, `DISK_SPACE_LOW`, etc.) to:
    1. What happened?
    2. Why it happened?
    3. How can you fix it?
    4. What action can the application perform?
- **Automatic Repair System**:
  - Detection of unregistered executable paths in system `PATH`.
  - Detection of broken custom configured paths.
  - Detection and one-click installation of missing Python dependencies.
  - 8-step safe repair workflow with mandatory automated backups and post-verification.
- **Compatibility Protection Engine**:
  - Compatibility matrices for `eSim v2.4`, `eSim v2.3`, and `eSim v2.2`.
  - Multi-status classification: `Recommended`, `Compatible`, `Warning`, `Incompatible`, `Unknown`.
  - Semantic versioning comparison using `packaging.version` (never alphabetical string comparison).
  - Protection against unverified upgrades breaking eSim netlists and libraries.
- **Cross-Platform Tool Installers**:
  - Windows backend supporting Winget and official standalone archives.
  - Linux backend supporting APT, DNF, and Pacman with privilege checks.
  - Pre-installation validation (network reachability, disk space, and directory permissions).
  - Post-installation verification executing `--version` to confirm binary functionality.
- **CustomTkinter Desktop GUI**:
  - **Dashboard**: System overview, readiness gauge, one-click scan card, quick issue alerts.
  - **Tool Manager**: Individual tool status cards, executable path resolution, install/update triggers.
  - **Dependency Checker**: Status chips for Python libraries, individual and batch installs.
  - **Repair Center**: Diagnostic cards, proposed change diffs, user confirmation dialogs, repair history.
  - **Compatibility Center**: Matrix view across eSim releases, compatibility rules explanation.
  - **Activity Logs**: Real-time log monitoring with text and JSON report export.
  - **Settings**: Theme switching (Dark/Light/System), target eSim version selector, custom path editors, dry-run mode toggle, automated backup restorer.
- **CLI Support**:
  - Headless `--scan` and `--json` terminal diagnostic modes.
  - Headless `--repair-all` automated safe repair mode.
  - `--dry-run` flag to preview system actions safely.
- **Comprehensive Automated Test Suite**:
  - 39 automated unit and integration tests across all core modules, mocking subprocess and platform operations.
