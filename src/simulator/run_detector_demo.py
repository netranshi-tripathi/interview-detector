import sys
import os
import json

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from env_loader import load_env
load_env()

from engine import InterviewSimulator
from detector import CandidateDetector

def main():
    scenario_name = sys.argv[1] if len(sys.argv) > 1 else 'macbook_pro'
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    scenario_path = os.path.join(current_dir, 'scenarios', f'{scenario_name}.json')

    print("==================================================")
    print("Sherlock Real-Time Candidate Detector Demo")
    print(f"Scenario: {scenario_name}")
    print("==================================================\n")

    if not os.path.exists(scenario_path):
        print(f"Error: Scenario file not found: {scenario_path}")
        sys.exit(1)

    # Load scenario
    with open(scenario_path, 'r', encoding='utf-8') as f:
        scenario_data = json.load(f)

    # Initialize Simulator & Detector
    simulator = InterviewSimulator(scenario_data)
    detector = CandidateDetector(simulator.metadata)

    # Set playback speed to 100x to run test instantly
    simulator.set_playback_speed(100.0)

    def handle_event(event):
        time_str = f"[T+{(event['timestamp'] / 1000.0):.1f}s]"
        event_type = event.get('type')
        data = event.get('data', {})
        pid = data.get('participantId')
        
        # Display event summary
        if event_type == 'PARTICIPANT_JOIN':
            print(f"\n{time_str} >>> EVENT: {data.get('displayName')} (ID: {pid}) joined.")
        elif event_type == 'DISPLAY_NAME_CHANGE':
            print(f"\n{time_str} >>> EVENT: {pid} renamed from \"{data.get('oldName')}\" to \"{data.get('newName')}\".")
        elif event_type == 'TRANSCRIPT_LINE':
            print(f"\n\033[90m{time_str} [Transcript] {pid}: \"{data.get('text')}\"\033[0m")
        
        # Process the event in the detector
        detector.process_event(event)

        # Get latest predictions
        predictions = detector.get_predictions()
        
        # Print candidate confidence table
        print(f"--- Confidence Scores at {time_str} ---")
        for p_id, pred in predictions.items():
            conf_bar = "█" * int(pred['confidence'] * 10) + "░" * (10 - int(pred['confidence'] * 10))
            is_highest = ""
            # Highlight max confidence
            other_confs = [p['confidence'] for i, p in predictions.items() if i != p_id]
            if pred['confidence'] > 0 and (not other_confs or pred['confidence'] >= max(other_confs)):
                is_highest = " 🌟 [CANDIDATE LEADER]"
            
            print(f"  {pred['displayName']:<18} (ID: {p_id}) |{conf_bar}| {int(pred['confidence']*100):>3}% confidence{is_highest}")
            for exp in pred['explanations']:
                print(f"    - {exp}")

    def handle_complete():
        print("\n==================================================")
        print("Simulation Completed successfully!")
        print("==================================================")

        # Final Summary
        final_preds = detector.get_predictions()
        candidate_id = None
        max_conf = -1.0
        
        for p_id, pred in final_preds.items():
            if pred['confidence'] > max_conf:
                max_conf = pred['confidence']
                candidate_id = p_id

        if candidate_id and max_conf > 0.5:
            candidate_pred = final_preds[candidate_id]
            print(f"\n🎯 Identified Candidate: {candidate_pred['displayName']} (ID: {candidate_id}) with {int(max_conf * 100)}% confidence.")
            print("Reasoning:")
            for exp in candidate_pred['explanations']:
                print(f"  - {exp}")
        else:
            print("\n❌ Failed to identify candidate with sufficient confidence.")
        print("==================================================")

    # Play back
    simulator.play(handle_event, on_complete=handle_complete, async_mode=False)

if __name__ == '__main__':
    main()
