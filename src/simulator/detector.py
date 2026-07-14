import difflib
from semantic_analyzer import SemanticAnalyzer

class CandidateDetector:
    """
    CandidateDetector parses live meeting events and calculates candidate confidence scores
    for each participant based on multiple weak signals: name similarity, webcam state,
    speaking time, and transcript semantics.
    """
    def __init__(self, metadata):
        self.candidate_name = metadata.get("candidateName", "").strip()
        self.candidate_email = metadata.get("candidateEmail", "").strip()
        self.interviewers = [name.strip() for name in metadata.get("interviewers", [])]
        
        self.participants = {}  # participantId -> participant state dict
        self.total_speaking_time = 0
        self.session_start_time = None
        self.session_latest_time = None
        
        self.semantic_analyzer = SemanticAnalyzer()
        self.semantic_scores = {}  # participantId -> list of (score, reasoning)

    def _get_or_create_participant(self, participant_id, timestamp):
        if participant_id not in self.participants:
            self.participants[participant_id] = {
                "participantId": participant_id,
                "displayName": "",
                "renameHistory": [],
                "webcamOn": False,
                "webcamOnTime": 0,
                "lastWebcamToggleTime": None,
                "speakingTime": 0,
                "isSpeaking": False,
                "lastSpeakingToggleTime": None,
                "joinTime": timestamp,
                "leaveTime": None
            }
        return self.participants[participant_id]

    def process_event(self, event):
        """
        Processes a single event and updates the internal state.
        """
        event_type = event.get("type")
        timestamp = event.get("timestamp", 0)
        data = event.get("data", {})
        pid = data.get("participantId")

        if not pid:
            return

        if self.session_start_time is None:
            self.session_start_time = timestamp
        self.session_latest_time = timestamp

        p = self._get_or_create_participant(pid, timestamp)

        # Update cumulative times based on current state before modifying state
        self._update_cumulative_times(p, timestamp)

        if event_type == "PARTICIPANT_JOIN":
            p["displayName"] = data.get("displayName", "")
            p["leaveTime"] = None
        
        elif event_type == "PARTICIPANT_LEAVE":
            p["leaveTime"] = timestamp
            p["webcamOn"] = False
            p["isSpeaking"] = False

        elif event_type == "DISPLAY_NAME_CHANGE":
            old_name = data.get("oldName", p["displayName"])
            new_name = data.get("newName", "")
            p["displayName"] = new_name
            if old_name and old_name not in p["renameHistory"]:
                p["renameHistory"].append(old_name)

        elif event_type == "WEBCAM_TOGGLE":
            status = data.get("status", "off") == "on"
            p["webcamOn"] = status
            p["lastWebcamToggleTime"] = timestamp

        elif event_type == "SPEAKING_ACTIVITY":
            is_speaking = data.get("isSpeaking", False)
            p["isSpeaking"] = is_speaking
            p["lastSpeakingToggleTime"] = timestamp

        elif event_type == "TRANSCRIPT_LINE":
            # Heuristic speaker turn timing
            duration = data.get("durationMs", 0)
            p["speakingTime"] += duration
            self.total_speaking_time += duration
            
            # Analyze line semantics
            text = data.get("text", "")
            score, reasoning = self.semantic_analyzer.analyze_line(p["displayName"], text)
            if pid not in self.semantic_scores:
                self.semantic_scores[pid] = []
            self.semantic_scores[pid].append((score, reasoning))

    def _update_cumulative_times(self, p, current_time):
        """Helper to accumulate active speaking and webcam times up to the current event timestamp."""
        # Accumulate webcam on time
        if p["webcamOn"] and p["lastWebcamToggleTime"] is not None:
            diff = current_time - p["lastWebcamToggleTime"]
            if diff > 0:
                p["webcamOnTime"] += diff
                p["lastWebcamToggleTime"] = current_time

        # Accumulate speaking time
        if p["isSpeaking"] and p["lastSpeakingToggleTime"] is not None:
            diff = current_time - p["lastSpeakingToggleTime"]
            if diff > 0:
                p["speakingTime"] += diff
                self.total_speaking_time += diff
                p["lastSpeakingToggleTime"] = current_time

    def get_predictions(self):
        """
        Calculates and returns candidate confidence scores and explanation logs
        for all active participants.
        """
        predictions = {}
        total_session_time = (self.session_latest_time - self.session_start_time) if self.session_start_time is not None else 0
        if total_session_time <= 0:
            total_session_time = 1

        for pid, p in self.participants.items():
            # Update their cumulative times to the final session time
            self._update_cumulative_times(p, self.session_latest_time)

            name = p["displayName"]
            rename_history = p["renameHistory"]
            all_names = [name] + rename_history

            # Check if participant is in the interviewer list
            is_interviewer = False
            matched_interviewer_name = ""
            for name_to_check in all_names:
                for interviewer in self.interviewers:
                    similarity = difflib.SequenceMatcher(None, name_to_check.lower(), interviewer.lower()).ratio()
                    if similarity > 0.8:
                        is_interviewer = True
                        matched_interviewer_name = interviewer
                        break
                if is_interviewer:
                    break

            if is_interviewer:
                predictions[pid] = {
                    "displayName": name,
                    "confidence": 0.0,
                    "explanations": [f"Matches interviewer name '{matched_interviewer_name}' (Excluded)"],
                    "signals": {
                        "name": 0.0,
                        "webcam": 0.0,
                        "speaking": 0.0,
                        "semantic": 0.0
                    }
                }
                continue

            explanations = []

            # 1. Name Similarity Signal (Weight: 0.25)
            max_name_sim = 0.0
            for name_to_check in all_names:
                # Compare to candidate name
                sim_name = difflib.SequenceMatcher(None, name_to_check.lower(), self.candidate_name.lower()).ratio()
                # Compare to email prefix
                sim_email = 0.0
                if self.candidate_email and "@" in self.candidate_email:
                    email_prefix = self.candidate_email.split("@")[0]
                    sim_email = difflib.SequenceMatcher(None, name_to_check.lower(), email_prefix.lower()).ratio()
                
                max_name_sim = max(max_name_sim, sim_name, sim_email)

            name_score = max_name_sim
            if max_name_sim > 0.8:
                explanations.append(f"Strong display name match with candidate name/email (+{int(name_score * 25)}%)")
            elif max_name_sim > 0.4:
                explanations.append(f"Partial display name match with candidate name/email (+{int(name_score * 25)}%)")
            else:
                # Generic names like MacBook Pro
                name_score = 0.1
                explanations.append("Generic display name with no candidate similarity (+2%)")

            # 2. Webcam Active Signal (Weight: 0.25)
            participant_presence = self.session_latest_time - p["joinTime"]
            if participant_presence <= 0:
                participant_presence = 1
            webcam_ratio = p["webcamOnTime"] / participant_presence
            webcam_score = webcam_ratio
            
            if webcam_ratio > 0.7:
                explanations.append(f"Webcam has been ON for {int(webcam_ratio * 100)}% of the meeting (+{int(webcam_score * 25)}%)")
            elif webcam_ratio > 0.1:
                explanations.append(f"Webcam has been ON intermittently ({int(webcam_ratio * 100)}%) (+{int(webcam_score * 25)}%)")
            else:
                webcam_score = 0.0
                explanations.append("Webcam has been mostly OFF (0%)")

            # 3. Speaking Activity Signal (Weight: 0.20)
            if self.total_speaking_time > 0:
                speaking_ratio = p["speakingTime"] / self.total_speaking_time
            else:
                speaking_ratio = 0.0

            if speaking_ratio > 0.1:
                speaking_score = 1.0
                explanations.append(f"Active conversational participant ({int(speaking_ratio * 100)}% talk share) (+20%)")
            elif speaking_ratio > 0.0:
                speaking_score = 0.5
                explanations.append(f"Minor speaking activity ({int(speaking_ratio * 100)}% talk share) (+10%)")
            else:
                speaking_score = 0.0
                explanations.append("Has not spoken during the call (0%)")

            # 4. Transcript Semantics Signal (Weight: 0.30)
            semantic_score = 0.5  # Neutral default
            sem_reason = "No conversational dialogue processed yet."
            
            if pid in self.semantic_scores and len(self.semantic_scores[pid]) > 0:
                scores = [val[0] for val in self.semantic_scores[pid]]
                reasons = [val[1] for val in self.semantic_scores[pid]]
                
                semantic_score = sum(scores) / len(scores)
                # Take latest reasoning for log reference
                sem_reason = reasons[-1]
            
            if semantic_score >= 0.65:
                explanations.append(f"Conversational intent strongly aligns with candidate role (+{int(semantic_score * 30)}%)")
            elif semantic_score <= 0.35:
                explanations.append(f"Conversational intent indicates interviewer/hosting role (+{int(semantic_score * 30)}%)")
            else:
                explanations.append(f"Conversational intent is neutral (+{int(semantic_score * 30)}%)")
                
            explanations.append(f"Semantic Check: {sem_reason}")

            # Aggregate Confidence Score
            confidence = (name_score * 0.25) + (webcam_score * 0.25) + (speaking_score * 0.20) + (semantic_score * 0.30)
            
            # Bound confidence between 0.0 and 1.0
            confidence = max(0.0, min(1.0, confidence))

            predictions[pid] = {
                "displayName": name,
                "confidence": round(confidence, 2),
                "explanations": explanations,
                "signals": {
                    "name": name_score,
                    "webcam": webcam_score,
                    "speaking": speaking_score,
                    "semantic": semantic_score
                }
            }

        return predictions
