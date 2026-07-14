import time
import threading

class InterviewSimulator:
    """
    Simulates a live interview event stream from a JSON scenario.
    """
    def __init__(self, scenario_data):
        if not scenario_data or "metadata" not in scenario_data or "events" not in scenario_data:
            raise ValueError("Invalid scenario format. Must contain 'metadata' and 'events'.")
        
        self.metadata = scenario_data["metadata"]
        # Sort events chronologically by timestamp
        self.events = sorted(scenario_data["events"], key=lambda e: e.get("timestamp", 0))
        self.current_index = 0
        self.is_playing = False
        self.playback_speed = 1.0  # 1.0 = real-time, 2.0 = double speed, etc.
        self.thread = None

    def reset(self):
        """Resets the simulator state back to the beginning."""
        self.pause()
        self.current_index = 0

    def pause(self):
        """Pauses the simulation playback."""
        self.is_playing = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.thread = None

    def is_complete(self):
        """Returns whether all events have been played."""
        return self.current_index >= len(self.events)

    def step(self):
        """
        Steps forward and returns the next event.
        Returns:
            dict or None: The executed event, or None if complete.
        """
        if self.is_complete():
            return None
        event = self.events[self.current_index]
        self.current_index += 1
        return event

    def play(self, on_event, on_complete=None, async_mode=False):
        """
        Starts playback, emitting events at their relative timestamps.
        
        Args:
            on_event (callable): Callback function for each event.
            on_complete (callable, optional): Callback when simulation finishes.
            async_mode (bool): If True, runs in a background thread.
        """
        if self.is_playing:
            return

        if self.is_complete():
            if on_complete:
                on_complete()
            return

        self.is_playing = True

        if async_mode:
            self.thread = threading.Thread(target=self._run, args=(on_event, on_complete))
            self.thread.daemon = True
            self.thread.start()
        else:
            self._run(on_event, on_complete)

    def _run(self, on_event, on_complete):
        while self.is_playing and not self.is_complete():
            current_event = self.events[self.current_index]
            previous_timestamp = self.events[self.current_index - 1]["timestamp"] if self.current_index > 0 else 0
            
            # Calculate sleep time based on timestamp diff and speed
            delay = (current_event.get("timestamp", 0) - previous_timestamp) / 1000.0  # timestamps are in ms
            adjusted_delay = delay / self.playback_speed

            if adjusted_delay > 0:
                time.sleep(adjusted_delay)

            # Re-check playing state after sleep
            if not self.is_playing:
                break

            event = self.step()
            if event:
                on_event(event)

        self.is_playing = False
        if on_complete:
            on_complete()

    def set_playback_speed(self, speed):
        """Sets the playback speed multiplier."""
        if speed <= 0:
            raise ValueError("Speed must be greater than zero.")
        self.playback_speed = speed
