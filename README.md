# LeiGo! – Bus Assistant for Leiden

LeiGo! is a small prototype that helps students find bus routes in Leiden using a chat interface.  
It is designed for university-related destinations such as lecture buildings and campus areas.

The project was built as part of a Human-Agent Interaction / multimodal interface assignment.

---

## What the app does

LeiGo! lets you ask simple questions like where you want to go, and it responds with bus information.  
In the multimodal version, the response is combined with a map that shows relevant locations and routes.

The app focuses on common student destinations, such as:
- Leiden Centraal
- Bio Science Park (Gorlaeus / Snellius)
- Lipsius
- KOG
- Pieterskerk area

---

## Features

- Chat interface built with **Streamlit**
- Two modes:
  - **Text-only**
  - **Text + map**
- Uses public transport data (GTFS)
- Map visualization using **Folium**
- Highlights university locations automatically when mentioned
- Draws bus routes on the map when route data is available

---


## Setup

1. **Install the required packages:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the application:**
   ```bash
   streamlit run app.py
   ```

3. **Usage:**
   - Open the URL provided in the terminal (usually `http://localhost:8501`).
   - Select "Text-only" or "Multimodal" from the sidebar.
   - Type a destination in the chat, for example: *"to Science Campus/ to Lipsius/ from Leiden Centraal to Gorlaeus"*

## Configuration
The OpenAI API key is currently stored directly in `app.py`. For a cleaner setup, move it to `.streamlit/secrets.toml`.

## Project scope and limitations
This is a prototype, not a complete navigation system. The focus is on student travel within Leiden, routes are not guaranteed to be optimal or real-time accurate. 
Some responses are generated using OpenAI and may contain minor inaccuracies. The system is mainly intended for experimentation and user studies.

