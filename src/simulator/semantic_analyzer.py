import os
import re
import dotenv

loaded = dotenv.load_dotenv()
class SemanticAnalyzer:
    """
    Analyzes transcript lines to determine if the speaker behaves like a candidate or an interviewer.
    Integrates with Google's Gemini API if GEMINI_API_KEY is in the environment,
    otherwise falls back to a regex-based heuristic classifier.
    """
    def __init__(self):
        self.api_key = os.environ.get("GEMINI_API_KEY")
        self.use_api = False
        
        if self.api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel("gemini-1.5-flash")
                self.use_api = True
                print("[SEMANTIC ENGINE] Gemini API initialized successfully.")
            except ImportError:
                print("[SEMANTIC ENGINE] google-generativeai library not installed. Using local heuristic fallback.")
            except Exception as e:
                print(f"[SEMANTIC ENGINE] Failed to initialize Gemini API ({e}). Using local heuristic fallback.")
        else:
            print("[SEMANTIC ENGINE] GEMINI_API_KEY not found in environment. Using local heuristic fallback.")

    def analyze_line(self, speaker_name, text):
        """
        Analyzes a single transcript line.
        Returns:
            float: A probability score (0.0 to 1.0) indicating likelihood of being the candidate.
            str: A short reasoning string.
        """
        if self.use_api:
            return self._analyze_with_api(speaker_name, text)
        else:
            return self._analyze_with_heuristics(speaker_name, text)

    def _analyze_with_api(self, speaker_name, text):
        prompt = (
            f"You are an AI analyzing a live interview transcript. Classify if the speaker '{speaker_name}' "
            f"is behaving like a candidate or an interviewer based on this single sentence:\n"
            f"\"{text}\"\n\n"
            f"Respond in EXACTLY the following format:\n"
            f"ROLE: [CANDIDATE or INTERVIEWER]\n"
            f"PROBABILITY: [Float between 0.0 and 1.0 indicating confidence that they are the candidate]\n"
            f"REASON: [One short sentence explaining why]"
        )
        try:
            response = self.model.generate_content(prompt)
            content = response.text.strip()
            
            role_match = re.search(r"ROLE:\s*(CANDIDATE|INTERVIEWER)", content, re.IGNORECASE)
            prob_match = re.search(r"PROBABILITY:\s*([0-9.]+)", content)
            reason_match = re.search(r"REASON:\s*(.*)", content, re.IGNORECASE)
            
            if role_match and prob_match:
                role = role_match.group(1).upper()
                prob = float(prob_match.group(1))
                reason = reason_match.group(1).strip() if reason_match else "Analyzed via LLM API."
                
                # If LLM classified as interviewer, the candidate probability is 1.0 - prob
                candidate_prob = prob if role == "CANDIDATE" else (1.0 - prob)
                return candidate_prob, f"LLM: {reason}"
        except Exception as e:
            # Fallback on API failure
            pass
            
        return self._analyze_with_heuristics(speaker_name, text)

    def _analyze_with_heuristics(self, speaker_name, text):
        text_lower = text.lower()
        
        # Interviewer cues: Asking questions, hosting, greeting, instructing
        interviewer_patterns = [
            r"\?", # Questions
            r"\b(welcome|candidate|resume|cv|background|experience|tell me about|how do you|why did you)\b",
            r"\b(let's start|introduce yourself|share your screen|write a function|coding test)\b",
            r"\b(silent observers|observers on the call|join silently)\b"
        ]
        
        # Candidate cues: Answering questions, introducing oneself, explaining experience, tech terms
        candidate_patterns = [
            r"\b(yes, i am|that's me|my name is|calls me|everyone calls me|i am using|my email is)\b",
            r"\b(in my previous job|worked on|developed|built|implemented|using|designed|project)\b",
            r"\b(sorry about that|laptop|defaulted|rename|display name|thank you|glad to be here)\b",
            r"\b(python|react|database|rag|pipeline|api|backend|frontend|model|architecture)\b"
        ]
        
        interviewer_hits = sum(1 for pat in interviewer_patterns if re.search(pat, text_lower))
        candidate_hits = sum(1 for pat in candidate_patterns if re.search(pat, text_lower))
        
        if interviewer_hits > candidate_hits:
            # High probability of being interviewer -> low probability of being candidate
            score = max(0.1, 0.4 - (interviewer_hits * 0.1))
            return score, "Phrasing aligns with interviewer hosting behaviors."
        elif candidate_hits > interviewer_hits:
            score = min(0.9, 0.6 + (candidate_hits * 0.1))
            return score, "Speech indicates answering behavior or details matching candidate profile."
        else:
            return 0.5, "Neutral conversational phrasing."
