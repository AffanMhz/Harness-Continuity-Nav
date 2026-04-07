"""Raspberry Pi PWM-based buzzer driver."""

import RPi.GPIO as GPIO
import threading
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class RPiBuzzerDriver:
    """PWM-based buzzer driver for Raspberry Pi using GPIO PWM."""

    def __init__(
        self,
        pwm_pin: int = 27,
        pwm_frequency: int = 1000,
        lock_freq: int = 1500,
        lock_duration: int = 100,
        verify_freq: int = 2500,
        verify_duration: int = 200,
        error_freq: int = 500,
        error_duration: int = 500
    ):
        """
        Initialize buzzer driver.

        Args:
            pwm_pin: BCM GPIO pin for PWM output
            pwm_frequency: Base PWM frequency in Hz
            lock_freq: Frequency for lock tone in Hz
            lock_duration: Duration for lock tone in ms
            verify_freq: Frequency for verify tone in Hz
            verify_duration: Duration for verify tone in ms
            error_freq: Frequency for error tone in Hz
            error_duration: Duration for error tone in ms
        """
        self._pin = pwm_pin
        self._pwm_freq = pwm_frequency
        self._lock_freq = lock_freq
        self._lock_duration = lock_duration
        self._verify_freq = verify_freq
        self._verify_duration = verify_duration
        self._error_freq = error_freq
        self._error_duration = error_duration

        self._pwm: Optional[GPIO.PWM] = None
        self._beep_thread: Optional[threading.Thread] = None
        self._stop_beep = threading.Event()

        self._setup_gpio()
        logger.info(f"RPiBuzzerDriver initialized on GPIO {pwm_pin}")

    def _setup_gpio(self) -> None:
        """Setup GPIO pin for PWM output."""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            GPIO.setup(self._pin, GPIO.OUT)
            self._pwm = GPIO.PWM(self._pin, self._pwm_freq)
            self._pwm.start(0)  # 0% duty cycle (off)
            logger.info(f"Buzzer GPIO setup on pin {self._pin}")
        except Exception as e:
            logger.error(f"Buzzer GPIO setup failed: {e}")
            raise

    def _beep_async(self, frequency: int, duration_ms: int) -> None:
        """Async beep implementation running in thread."""
        try:
            duration_s = duration_ms / 1000.0
            
            if not self._pwm:
                logger.warning("PWM not initialized")
                return
            
            # Set frequency and duty cycle
            self._pwm.ChangeFrequency(frequency)
            self._pwm.ChangeDutyCycle(50)  # 50% duty cycle for good sound
            
            # Wait for duration while checking stop event
            start_time = time.time()
            while time.time() - start_time < duration_s and not self._stop_beep.is_set():
                time.sleep(0.01)
            
            # Turn off
            self._pwm.ChangeDutyCycle(0)
            logger.debug(f"Beep complete: {frequency}Hz for {duration_ms}ms")
            
        except Exception as e:
            logger.error(f"Beep error: {e}")

    def beep_lock(self) -> None:
        """Play lock tone (short beep when wire locked)."""
        self._play_beep(self._lock_freq, self._lock_duration)
        logger.debug(f"Lock beep: {self._lock_freq}Hz, {self._lock_duration}ms")

    def beep_verify(self) -> None:
        """Play verify tone (when circuit verified)."""
        self._play_beep(self._verify_freq, self._verify_duration)
        logger.debug(f"Verify beep: {self._verify_freq}Hz, {self._verify_duration}ms")

    def beep_error(self) -> None:
        """Play error tone."""
        self._play_beep(self._error_freq, self._error_duration)
        logger.debug(f"Error beep: {self._error_freq}Hz, {self._error_duration}ms")

    def beep_custom(self, frequency: int, duration_ms: int) -> None:
        """Play custom tone."""
        self._play_beep(frequency, duration_ms)
        logger.debug(f"Custom beep: {frequency}Hz, {duration_ms}ms")

    def beep_success(self) -> None:
        """Alias for beep_verify() for backward compatibility."""
        self.beep_verify()

    def _play_beep(self, frequency: int, duration_ms: int) -> None:
        """Internal beep method with debouncing."""
        # Stop any previous beep
        self._stop_beep.set()
        if self._beep_thread and self._beep_thread.is_alive():
            self._beep_thread.join(timeout=1.0)

        # Start new beep
        self._stop_beep.clear()
        self._beep_thread = threading.Thread(
            target=self._beep_async,
            args=(frequency, duration_ms),
            daemon=True
        )
        self._beep_thread.start()

    def stop(self) -> None:
        """Stop any playing tone."""
        self._stop_beep.set()
        if self._beep_thread and self._beep_thread.is_alive():
            self._beep_thread.join(timeout=1.0)
        if self._pwm:
            try:
                self._pwm.ChangeDutyCycle(0)
            except Exception as e:
                logger.warning(f"Error stopping PWM: {e}")

    def cleanup(self) -> None:
        """Cleanup resources and stop PWM."""
        try:
            self.stop()
            if self._pwm:
                self._pwm.stop()
            GPIO.cleanup(self._pin)
            logger.info("Buzzer cleaned up")
        except Exception as e:
            logger.warning(f"Buzzer cleanup warning: {e}")
