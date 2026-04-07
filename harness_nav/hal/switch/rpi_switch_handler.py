"""Raspberry Pi GPIO switch handler with debouncing."""

import RPi.GPIO as GPIO
import threading
import time
import logging
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class RPiDualSwitchHandler:
    """Dual switch handler for Raspberry Pi GPIO (limit switch + metal plate)."""

    def __init__(
        self,
        limit_switch_pin: int = 17,
        metal_plate_pin: int = 27,
        debounce_ms: int = 50,
        pull_up: bool = True
    ):
        """
        Initialize dual switch handler.

        Args:
            limit_switch_pin: BCM GPIO pin for limit switch (wire lock)
            metal_plate_pin: BCM GPIO pin for metal plate (verify)
            debounce_ms: Debounce time in milliseconds
            pull_up: Use pull-up resistors (True for active-LOW switches)
        """
        self._limit_pin = limit_switch_pin
        self._metal_pin = metal_plate_pin
        self._debounce_s = debounce_ms / 1000.0
        self._pull_up = pull_up

        self._lock_callback: Optional[Callable] = None
        self._verify_callback: Optional[Callable] = None

        self._monitor_thread: Optional[threading.Thread] = None
        self._monitoring = False
        self._stop_event = threading.Event()

        # State tracking for debouncing
        self._last_lock_press = 0.0
        self._last_verify_press = 0.0
        self._lock_pressed = False
        self._verify_pressed = False

        self._setup_gpio()

    def _setup_gpio(self) -> None:
        """Setup GPIO pins for input with pull-up."""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)

            pull_up_mode = GPIO.PUD_UP if self._pull_up else GPIO.PUD_DOWN
            GPIO.setup(self._limit_pin, GPIO.IN, pull_up_down=pull_up_mode)
            GPIO.setup(self._metal_pin, GPIO.IN, pull_up_down=pull_up_mode)

            logger.info(
                f"RPiDualSwitchHandler initialized: "
                f"limit_switch={self._limit_pin}, metal_plate={self._metal_pin}"
            )
        except Exception as e:
            logger.error(f"GPIO setup failed: {e}")
            raise

    def start_monitoring(self) -> None:
        """Start monitoring both switches in background thread."""
        if self._monitoring:
            return

        self._monitoring = True
        self._stop_event.clear()
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
        logger.info("Switch monitoring started")

    def stop_monitoring(self) -> None:
        """Stop monitoring switches."""
        if not self._monitoring:
            return

        self._monitoring = False
        self._stop_event.set()
        if self._monitor_thread:
            self._monitor_thread.join(timeout=1.0)
        logger.info("Switch monitoring stopped")

    def _monitor_loop(self) -> None:
        """Main monitoring loop running in background thread."""
        while self._monitoring and not self._stop_event.is_set():
            try:
                now = time.monotonic()

                # Check limit switch
                limit_input = GPIO.input(self._limit_pin)
                limit_pressed = (limit_input == GPIO.LOW) if self._pull_up else (limit_input == GPIO.HIGH)
                
                if limit_pressed != self._lock_pressed:
                    if limit_pressed and now - self._last_lock_press >= self._debounce_s:
                        self._lock_pressed = True
                        self._last_lock_press = now
                        if self._lock_callback:
                            try:
                                self._lock_callback()
                            except Exception as e:
                                logger.error(f"Lock callback error: {e}")
                    elif not limit_pressed:
                        self._lock_pressed = False

                # Check metal plate switch
                verify_input = GPIO.input(self._metal_pin)
                verify_pressed = (verify_input == GPIO.LOW) if self._pull_up else (verify_input == GPIO.HIGH)
                
                if verify_pressed != self._verify_pressed:
                    if verify_pressed and now - self._last_verify_press >= self._debounce_s:
                        self._verify_pressed = True
                        self._last_verify_press = now
                        if self._verify_callback:
                            try:
                                self._verify_callback()
                            except Exception as e:
                                logger.error(f"Verify callback error: {e}")
                    elif not verify_pressed:
                        self._verify_pressed = False

                time.sleep(0.005)  # 5ms polling interval

            except Exception as e:
                logger.error(f"Monitor loop error: {e}")
                time.sleep(0.1)

    def set_lock_callback(self, callback: Callable[[], None]) -> None:
        """Set callback for limit switch (wire lock) events."""
        self._lock_callback = callback

    def set_verify_callback(self, callback: Callable[[], None]) -> None:
        """Set callback for metal plate (verify) events."""
        self._verify_callback = callback

    def cleanup(self) -> None:
        """Cleanup resources."""
        self.stop_monitoring()
        try:
            GPIO.cleanup()
            logger.info("GPIO cleaned up")
        except Exception as e:
            logger.warning(f"GPIO cleanup warning: {e}")
