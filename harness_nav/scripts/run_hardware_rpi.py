#!/usr/bin/env python3
"""
HarnessNav - Raspberry Pi Hardware Mode Entry Point

Main application for Raspberry Pi with GPIO-based limit switch,
metal plate verification, and PWM buzzer feedback.

This script is designed to run as a systemd service or standalone.
"""

import sys
import signal
import logging
from pathlib import Path

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

from harness_nav.gui.main_window import MainWindow
from harness_nav.hal.switch.rpi_switch_handler import RPiDualSwitchHandler
from harness_nav.hal.buzzer.rpi_buzzer_driver import RPiBuzzerDriver


# ============================================================
# Logging Configuration
# ============================================================

def setup_logging():
    """Setup logging for Raspberry Pi (console + file)."""
    handlers = [logging.StreamHandler()]

    # Add file handler on Linux systems
    if sys.platform.startswith('linux'):
        try:
            handlers.append(logging.FileHandler('/var/log/harness_nav.log'))
        except PermissionError:
            # Fall back to home directory if /var/log not writable
            log_file = Path.home() / 'harness_nav.log'
            handlers.append(logging.FileHandler(str(log_file)))

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=handlers
    )


setup_logging()
logger = logging.getLogger(__name__)


# ============================================================
# Raspberry Pi GPIO Configuration
# ============================================================
# These can be customized for different pin assignments
#
# For Raspberry Pi 4/5 GPIO pins, see: https://pinout.xyz/
# All pin numbers use BCM (Broadcom) GPIO numbering
# ============================================================

# Limit Switch GPIO (Wire Lock Detection)
# BCM GPIO 17 = Pin 11 on 40-pin header
# Active LOW (pulled to ground when pressed)
LIMIT_SWITCH_PIN = 17

# Metal Plate (Verify Connectivity) GPIO
# BCM GPIO 27 = Pin 13 on 40-pin header  
# Active LOW (pulled to ground when pressed)
METAL_PLATE_PIN = 27

# Buzzer PWM Output
# BCM GPIO 27 = Pin 13 on 40-pin header
# Note: Both metal plate and buzzer can share GPIO 27 if metal plate
# is momentary-only. For simultaneous use, use different pin.
# Alternative buzzer pins: GPIO 12, GPIO 13, GPIO 18, GPIO 19
BUZZER_PIN = 27

# Debounce time in milliseconds (prevents electrical noise)
DEBOUNCE_MS = 50

# Buzzer tone frequencies (Hz)
LOCK_FREQ = 1500          # Short beep when wire is locked
LOCK_DURATION = 100       # Duration in milliseconds

VERIFY_FREQ = 2500        # Longer beep when circuit verified
VERIFY_DURATION = 200

ERROR_FREQ = 500          # Low tone for errors
ERROR_DURATION = 500


# ============================================================
# Application Class
# ============================================================

class HarnessNavApp:
    """Main application controller for Raspberry Pi hardware mode."""

    def __init__(self):
        """Initialize the Qt application."""
        self.app = QApplication(sys.argv)
        self.window: Optional[MainWindow] = None
        self.switch: Optional[RPiDualSwitchHandler] = None
        self.buzzer: Optional[RPiBuzzerDriver] = None

        # Handle Ctrl+C gracefully
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        # Timer to allow signal handling in Qt event loop
        self._signal_timer = QTimer()
        self._signal_timer.timeout.connect(lambda: None)
        self._signal_timer.start(100)

        logger.info("HarnessNavApp initialized")

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals (SIGINT, SIGTERM) gracefully."""
        logger.info(f"Received signal {signum}, shutting down...")
        self.cleanup()
        self.app.quit()

    def setup(self):
        """Initialize all hardware components and create GUI."""
        logger.info("Starting Harness Navigation System on Raspberry Pi...")

        try:
            # Load patterns file
            patterns_file = PROJECT_ROOT / "harness_nav" / "data" / "patterns.json"
            if not patterns_file.exists():
                logger.error(f"Patterns file not found: {patterns_file}")
                raise FileNotFoundError(f"Cannot find patterns.json at {patterns_file}")

            # Create main window
            self.window = MainWindow(patterns_file=str(patterns_file))
            self.window.setWindowTitle("Harness Navigation System - Raspberry Pi")

            # Enable hardware mode (hides GUI buttons, uses GPIO instead)
            self.window.set_hardware_mode(True)
            logger.info("Hardware mode enabled")

            # Initialize buzzer
            logger.info(f"Initializing buzzer on GPIO {BUZZER_PIN}")
            try:
                self.buzzer = RPiBuzzerDriver(
                    pwm_pin=BUZZER_PIN,
                    pwm_frequency=1000,
                    lock_freq=LOCK_FREQ,
                    lock_duration=LOCK_DURATION,
                    verify_freq=VERIFY_FREQ,
                    verify_duration=VERIFY_DURATION,
                    error_freq=ERROR_FREQ,
                    error_duration=ERROR_DURATION
                )
            except Exception as e:
                logger.warning(f"Buzzer initialization failed (continuing without): {e}")
                self.buzzer = None

            # Initialize dual switch handler
            logger.info(
                f"Initializing switches: "
                f"limit_switch={LIMIT_SWITCH_PIN}, metal_plate={METAL_PLATE_PIN}"
            )
            try:
                self.switch = RPiDualSwitchHandler(
                    limit_switch_pin=LIMIT_SWITCH_PIN,
                    metal_plate_pin=METAL_PLATE_PIN,
                    debounce_ms=DEBOUNCE_MS,
                    pull_up=True  # Active LOW switches with internal pull-ups
                )

                # Connect hardware callbacks to GUI
                self.switch.set_lock_callback(self._on_lock_switch)
                self.switch.set_verify_callback(self._on_verify_switch)

                # Start monitoring for switch presses
                self.switch.start_monitoring()
                logger.info("Switch monitoring started")

            except Exception as e:
                logger.error(f"Switch initialization failed: {e}")
                raise

            logger.info("Hardware initialization complete")

        except Exception as e:
            logger.exception(f"Setup failed: {e}")
            raise

    def _on_lock_switch(self):
        """Called when limit switch detects wire is locked."""
        logger.debug("Limit switch pressed")
        if self.window and self.window.trigger_lock():
            if self.buzzer:
                try:
                    self.buzzer.beep_lock()
                except Exception as e:
                    logger.warning(f"Buzzer error: {e}")
            logger.info("Wire locked successfully")
        else:
            logger.warning("Lock trigger rejected by GUI")

    def _on_verify_switch(self):
        """Called when metal plate detects circuit complete."""
        logger.debug("Metal plate switch pressed")
        if self.window and self.window.trigger_verify():
            if self.buzzer:
                try:
                    self.buzzer.beep_verify()
                except Exception as e:
                    logger.warning(f"Buzzer error: {e}")
            logger.info("Wire verified successfully")
        else:
            logger.warning("Verify trigger rejected by GUI")

    def run(self):
        """Run the application."""
        try:
            self.setup()

            # Show window
            # For touchscreen displays, uncomment the line below:
            # self.window.showFullScreen()
            self.window.show()

            logger.info("Application started successfully")
            return self.app.exec_()
        except Exception as e:
            logger.exception(f"Application error: {e}")
            raise

    def cleanup(self):
        """Clean up resources (GPIO, threads, etc.)."""
        logger.info("Cleaning up resources...")
        try:
            if self.switch:
                self.switch.cleanup()
                logger.info("Switches cleaned up")
            if self.buzzer:
                self.buzzer.cleanup()
                logger.info("Buzzer cleaned up")
            logger.info("Cleanup complete")
        except Exception as e:
            logger.error(f"Cleanup error: {e}")


# ============================================================
# Entry Point
# ============================================================

def main():
    """Main entry point for the application."""
    logger.info("=" * 60)
    logger.info("HarnessNav - Starting on Raspberry Pi")
    logger.info("=" * 60)

    try:
        app = HarnessNavApp()
        exit_code = app.run()
        app.cleanup()
        sys.exit(exit_code)

    except KeyboardInterrupt:
        logger.info("Interrupted by user (Ctrl+C)")
        sys.exit(0)

    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
