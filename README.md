# Sherlock Real-Time Interview Candidate Detector

This repository contains a working prototype of the **Sherlock Candidate Identification System**, built as part of the Sherlock Internship Challenge. 

The system automatically identifies the interview candidate in a live meeting by combining multiple weak signals in real time, handling ambiguous situations like nicknames, generic names (e.g. "MacBook Pro"), and silent observers.

---

## Architecture Overview

The system uses a modular, real-time pipeline to ingest meeting events and compute running candidate confidence levels.

```mermaid
flowchart TD
    subgraph Data Layer
        E[Live Event Streams] -->|Ingested| D[Candidate Detector]
        M[External Metadata] -->|Loaded| D
    end

    subgraph Signals Processing
        D --> S1[Name Similarity Assessor]
        D --> S2[Interviewer Blacklist Filter]
        D --> S3[Webcam Activity Assessor]
        D --> S4[Speaking Share Assessor]
        D --> S5[Transcript Semantic Assessor]
    end

    subgraph Decision Engine
        S2 -->|If Name Matches Interviewer| Exclude[Excludes - Confidence: 0.0]
        S1 & S3 & S4 & S5 -->|Weights: 25% Name, 25% Webcam, 20% Speaking, 30% Semantics| Combiner[Weighted Sum combiner]
        Combiner -->|Updates State| Out[Running Predictions & Explanations]
    end
```

### Supported Signal Categories:
1. **Name Similarity (25% Weight):** Measures resemblance of participant display name against the target candidate name and email prefix using Levenshtein distance string similarity.
2. **Webcam Status (25% Weight):** Calculates active video usage ratio. Candidates are expected to have webcams ON.
3. **Conversational Speaking Share (20% Weight):** Compares individual speech turns to total meeting talk time to detect verbal engagement (candidates) versus silence (observers).
4. **Transcript Semantics (30% Weight):** Evaluates speaker text segments using a generative LLM (or robust keyword fallback) to score whether turns align with candidate vs interviewer roles.
5. **Exclusion Check (Gate):** Filters out participants who match known interviewer names.

---

## Project Structure

```text
├── streamlit_app.py             # Streamlit Interactive Web Dashboard (Python)
├── src/
│   ├── simulator/
│   │   ├── engine.py            # Python core simulator
│   │   ├── detector.py          # Python candidate scoring logic
│   │   ├── semantic_analyzer.py # Transcript semantics engine
│   │   ├── run_demo.py          # CLI runner for printing events
│   │   ├── run_detector_demo.py # CLI runner for live scoring feedback
│   │   └── scenarios/
│   │       ├── macbook_pro.json     # Test Scenario 1 (Rename Case)
│   │       ├── nickname.json        # Test Scenario 2 (Ambiguity Case)
│   │       └── silent_observer.json # Test Scenario 3 (Silence Exclusion Case)
```

---

## How to Run

### 1. Interactive Web Dashboard (Streamlit)
To run the web app dashboard, ensure you have Streamlit installed, then launch it:

1. Install requirements:
   ```bash
   pip install streamlit
   ```
2. Launch the Streamlit application:
   ```bash
   streamlit run streamlit_app.py
   ```
3. Open the local address provided (typically `http://localhost:8501`) in your browser.
4. Select a scenario from the sidebar and click **Start Simulation**.

### 2. Python CLI Demos
For automated terminal output:

- **Run basic event simulation:**
  ```bash
  python src/simulator/run_demo.py macbook_pro
  ```
- **Run candidate detector with live console score tracking:**
  ```bash
  python src/simulator/run_detector_demo.py macbook_pro
  ```
  *(You can replace `macbook_pro` with `nickname` or `silent_observer` to test other cases).*

---

## Assumptions
- **Video Feed Availability:** The target candidate has their camera enabled for the majority of their presence, while observers keep their feeds off.
- **Interviewer Reference:** A static list of interviewer names is available through calendar metadata to construct the exclusion list.
- **Participation:** Silent observers will not contribute verbal dialogue to the meeting (0% speaking share), and candidates talk interactively (taking up between 25% and 75% of the overall speaking time).
- **Semantics:** Transcript comments from the candidate are more likely to contain confirmation markers, experience statements, or technical terms, whereas interviewers utilize welcoming or question markers.
