# Harness Navigation System - Project Status

## Project Overview
A GUI-controlled wire harness connectivity testing system for BeagleBone Black with:
- 8x8 LED matrix display (simplified from original 64x64 plan)
- PyQt5 GUI interface
- Two-stage verification workflow (limit switch + metal plate)
- Audio feedback with different tones for lock/verify events
- Pattern management with JSON storage

---

## What Has Been Achieved

### 1. Core Data Models (`harness_nav/core/patterns/models.py`)
- [x] `TestState` enum: IDLE, PATTERN_LOADED, TESTING, COMPLETE, ERROR
- [x] `LEDStatus` enum: OFF, PENDING, ACTIVE, LOCKED, VERIFIED, ERROR
- [x] `Pattern` class with:
  - LED position tracking (1-64 numbering for 8x8 grid)
  - Coordinate conversion: `led_to_xy()`, `xy_to_led()`
  - Two-stage workflow: `select_led()`, `lock_active_led()`, `verify_active_led()`
  - Progress tracking: `verified_count`, `progress_percent`, `is_complete`
  - Auto-advance: `auto_select_next()`

### 2. Pattern Management (`harness_nav/core/patterns/pattern_loader.py`)
- [x] JSON-based pattern storage
- [x] Load/save patterns from `patterns.json`
- [x] Pattern CRUD operations
- [x] Sample pattern generation

### 3. GUI Layer

#### Main Window (`harness_nav/gui/main_window.py`)
- [x] Dark theme interface
- [x] Pattern selection dropdown with New/Edit/Delete buttons
- [x] Test controls: Start/Stop, Reset
- [x] Two-stage verification buttons: "1. Lock Wire" and "2. Verify Connection"
- [x] Progress bar with percentage display
- [x] Current LED indicator
- [x] Step-by-step status labels
- [x] Hardware mode toggle (hides buttons when using GPIO)
- [x] Emergency exit shortcuts: Escape, Ctrl+Q, F10
- [x] `trigger_lock()` and `trigger_verify()` methods for GPIO callbacks

#### Grid Widget (`harness_nav/gui/widgets/grid_widget.py`)
- [x] 8x8 clickable LED grid (60x60px buttons)
- [x] Color coding:
  - Gray: Off/not in pattern
  - Yellow: Pending verification
  - Cyan: Active (with blinking animation)
  - Orange: Locked (wire inserted)
  - Green: Verified
  - Red: Error
- [x] Blinking animation for active LED (500ms interval via QTimer)
- [x] Click signals for LED selection

#### Pattern Editor (`harness_nav/gui/pattern_editor.py`)
- [x] Interactive 8x8 grid for pattern creation
- [x] Toggle buttons to select/deselect LEDs
- [x] Pattern name, description, ID fields
- [x] Save to JSON file

### 4. Hardware Abstraction Layer (HAL)

#### LED Matrix (`harness_nav/hal/led_matrix/led_matrix.py`)
- [x] Abstract base class with standard interface
- [x] Mock implementation for PC development
- [x] Real implementation with BeagleBone support:
  - Adafruit NeoPixel library
  - LEDscape library (PRU-based)
  - Automatic fallback to mock

#### Switch Handler (`harness_nav/hal/switch/switch_handler.py`)
- [x] Single switch handler with debouncing
- [x] **Dual switch handler** for two-stage verification:
  - Limit switch (wire locked) - P9_12
  - Metal plate (verify connectivity) - P9_14
- [x] Separate callbacks for each input
- [x] Mock implementations for PC testing

#### Buzzer Driver (`harness_nav/hal/buzzer/buzzer_driver.py`)
- [x] PWM-based buzzer control
- [x] Different tones:
  - Lock tone: 1500Hz, 100ms
  - Verify tone: 2500Hz, 200ms
  - Error tone: 500Hz, 500ms
- [x] Custom frequency/duration support
- [x] Mock implementation for PC testing

### 5. Application Entry Points

#### Desktop Mode (`harness_nav/scripts/run_desktop.py`)
- [x] Runs GUI with visible test buttons
- [x] Uses mock hardware components
- [x] For development/testing on PC

#### Hardware Mode (`harness_nav/scripts/run_hardware.py`)
- [x] Full BeagleBone Black application
- [x] Real hardware initialization
- [x] GPIO callbacks for limit switch and metal plate
- [x] Buzzer feedback integration
- [x] Signal handlers for graceful shutdown
- [x] Logging to `/var/log/harness_nav.log`

### 6. Deployment Infrastructure

#### Systemd Service (`deploy/harness-nav.service`)
- [x] Auto-start on boot
- [x] Runs as `debian` user
- [x] Targets graphical display
- [x] Auto-restart on failure

#### Scripts
- [x] `deploy/install.sh` - Installation automation
- [x] `deploy/uninstall.sh` - Cleanup automation
- [x] `harness_nav/scripts/deploy_to_beaglebone.sh` - Remote deployment

### 7. Configuration Files
- [x] `harness_nav/config/settings.yaml` - Application settings
- [x] `harness_nav/config/pins.yaml` - GPIO pin assignments
- [x] `harness_nav/config/led_layout.yaml` - LED panel configuration
- [x] `harness_nav/data/patterns.json` - Test patterns
- [x] `harness_nav/requirements.txt` - Python dependencies

---

## What Is Pending

### 1. Hardware Testing on BeagleBone Black
- [ ] Test GUI display on 7" Waveshare LCD
- [ ] Test limit switch GPIO input (P9_12)
- [ ] Test metal plate GPIO input (P9_14)
- [ ] Test buzzer PWM output (P9_16)
- [ ] Test WS2812 LED matrix (if using physical LEDs)
- [ ] Verify two-stage workflow with actual hardware

### 2. Physical LED Matrix Integration
- [ ] Connect and test WS2812 8x8 LED panel
- [ ] Verify LED numbering matches GUI
- [ ] Synchronize GUI grid with physical LEDs
- [ ] Test PRU-based LED control (if needed for timing)

### 3. Testing & Validation
- [ ] Unit tests for pattern models
- [ ] Unit tests for HAL components
- [ ] Integration tests on BeagleBone
- [ ] End-to-end workflow testing
- [ ] Performance testing (LED refresh rate)

### 4. Documentation
- [ ] Update README.md with two-stage workflow
- [ ] Add hardware wiring diagram
- [ ] Document pin connections
- [ ] Troubleshooting guide

### 5. Optional Enhancements
- [ ] Multiple pattern file support
- [ ] Pattern import/export
- [ ] Test result logging/history
- [ ] Audio/visual feedback customization
- [ ] Touchscreen optimization for 7" display

---

## Current Workflow

```
1. Select Pattern → LEDs in pattern turn YELLOW (pending)
2. Start Test → First LED starts BLINKING (active)
3. Insert wire, lock in slot → Limit switch triggers → LED turns ORANGE, beep (1500Hz)
4. Touch wire on metal plate → Circuit completes → LED turns GREEN, beep (2500Hz)
5. Auto-advance to next LED → Repeat steps 3-4
6. All LEDs verified → Test COMPLETE
```

---

## File Structure

```
HarnessNav/
├── README.md
├── PLAN.md                      # This file
├── deploy/
│   ├── harness-nav.service      # Systemd auto-start
│   ├── install.sh               # Deployment installer
│   └── uninstall.sh             # Cleanup script
└── harness_nav/
    ├── requirements.txt
    ├── config/
    │   ├── settings.yaml
    │   ├── pins.yaml
    │   └── led_layout.yaml
    ├── data/
    │   └── patterns.json
    ├── core/
    │   └── patterns/
    │       ├── models.py        # Data models
    │       └── pattern_loader.py
    ├── gui/
    │   ├── main_window.py       # Main app window
    │   ├── pattern_editor.py    # Pattern creation
    │   └── widgets/
    │       └── grid_widget.py   # 8x8 LED grid
    ├── hal/
    │   ├── led_matrix/
    │   │   └── led_matrix.py
    │   ├── switch/
    │   │   └── switch_handler.py  # Dual switch support
    │   └── buzzer/
    │       └── buzzer_driver.py   # Lock/verify tones
    └── scripts/
        ├── run_desktop.py       # PC testing
        └── run_hardware.py      # BeagleBone deployment
```

---

## Quick Commands

### Run on PC (Desktop Mode)
```bash
cd HarnessNav
pip install -r harness_nav/requirements.txt
python harness_nav/scripts/run_desktop.py
```

### Deploy to BeagleBone Black
```bash
# Copy files
scp -r harness_nav debian@beaglebone.local:~/HarnessNav/

# SSH and install
ssh debian@beaglebone.local
cd ~/HarnessNav
pip3 install -r harness_nav/requirements.txt

# Test run
python3 harness_nav/scripts/run_hardware.py

# Enable auto-start
sudo cp deploy/harness-nav.service /etc/systemd/system/
sudo systemctl enable harness-nav
sudo systemctl start harness-nav
```

### Exit Application
- Press **Escape**, **Ctrl+Q**, or **F10**

---

## Pin Connections (BeagleBone Black)

| Component | Pin | Description |
|-----------|-----|-------------|
| Limit Switch | P9_12 | Detects wire locked in slot |
| Metal Plate | P9_14 | Detects wire touching plate |
| Buzzer | P9_16 | PWM audio feedback |
| LED Data | P8_11 | WS2812 LED data (if used) |
