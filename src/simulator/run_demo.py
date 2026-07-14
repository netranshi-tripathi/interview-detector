import sys
import os
import json

# Ensure stdout handles UTF-8 on Windows consoles to prevent UnicodeEncodeError
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from env_loader import load_env
load_env()

from engine import InterviewSimulator

def main():
    # Select scenario to load
    scenario_name = sys.argv[1] if len(sys.argv) > 1 else 'macbook_pro'
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    scenario_path = os.path.join(current_dir, 'scenarios', f'{scenario_name}.json')

    print("==================================================")
    print("Starting Interview Simulator (Python)")
    print(f"Scenario: {scenario_name}")
    print(f"File: {scenario_path}")
    print("==================================================\n")

    if not os.path.exists(scenario_path):
        print(f"Error: Scenario file not found: {scenario_path}")
        print("Available scenarios: macbook_pro, nickname, silent_observer")
        sys.exit(1)

    # Load and parse scenario
    with open(scenario_path, 'r', encoding='utf-8') as f:
        scenario_data = json.load(f)

    # Initialize simulator
    simulator = InterviewSimulator(scenario_data)

    # Print interview metadata
    metadata = simulator.metadata
    print(f"Candidate Name:  {metadata.get('candidateName')}")
    print(f"Candidate Email: {metadata.get('candidateEmail')}")
    print(f"Interviewers:    {', '.join(metadata.get('interviewers', []))}")
    print(f"Schedule:        {metadata.get('schedule')}")
    print(f"Total Events:    {len(simulator.events)}")
    print("--------------------------------------------------\n")

    # Run at 10x speed for testing
    simulator.set_playback_speed(10.0)

    def handle_event(event):
        time_str = f"[T+{(event['timestamp'] / 1000.0):.1f}s]"
        event_type = event.get('type')
        data = event.get('data', {})
        pid = data.get('participantId')

        if event_type == 'PARTICIPANT_JOIN':
            print(f"{time_str} [JOIN] {data.get('displayName')} (ID: {pid}) joined the meeting.")
        elif event_type == 'PARTICIPANT_LEAVE':
            print(f"{time_str} [LEAVE] Participant (ID: {pid}) left the meeting.")
        elif event_type == 'WEBCAM_TOGGLE':
            status = data.get('status', '').upper()
            print(f"{time_str} [WEBCAM] Webcam for (ID: {pid}) turned {status}.")
        elif event_type == 'SPEAKING_ACTIVITY':
            if data.get('isSpeaking'):
                print(f"{time_str} [SPEAKING_START] (ID: {pid}) started speaking.")
            else:
                print(f"{time_str} [SPEAKING_STOP] (ID: {pid}) stopped speaking.")
        elif event_type == 'DISPLAY_NAME_CHANGE':
            print(f"{time_str} [RENAME] (ID: {pid}) changed name from \"{data.get('oldName')}\" to \"{data.get('newName')}\".")
        elif event_type == 'TRANSCRIPT_LINE':
            # Cyan color coding for transcript line
            print(f"\033[96m{time_str} [TRANSCRIPT] [{pid}]: \"{data.get('text')}\" ({data.get('durationMs')}ms)\033[0m")
        else:
            print(f"{time_str} [EVENT] Unknown Event: {event_type} - {data}")

    def handle_complete():
        print("\n==================================================")
        print("Simulation complete! All events processed.")
        print("==================================================")

    # Start playback (synchronously in main thread)
    simulator.play(handle_event, on_complete=handle_complete, async_mode=False)

if __name__ == '__main__':
    main()
