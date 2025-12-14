import streamlit as st
from openai import OpenAI
import folium
from branca.element import Figure
import requests
import os
from dotenv import load_dotenv
from routing import get_routes_leiden_centraal_to_science_campus
from routing import get_route_shape_points

# Load environment variables from .env file
load_dotenv()

# --- Configuration ---
API_KEY = os.getenv('OPENAI_API_KEY')

if not API_KEY:
    st.error("⚠️ OPENAI_API_KEY not found. Please create a .env file with your API key. See .env.example for reference.")
    st.stop()

# --- OpenAI Client Setup ---
client = OpenAI(api_key=API_KEY)

# --- System Prompt ---
SYSTEM_PROMPT = """
You are LeiGo!, a bus-navigation assistant for Leiden University students.

Rules:
1. Always give bus number, direction/destination, and stop name.
2. If a location is unknown, DO NOT say you don't know it. Provide the closest reasonable route or ask for clarification politely.
3. Prioritize routes starting from Leiden Centraal unless the user specifies otherwise.
4. Keep answers short, clear, and student-friendly.
5. If no bus is needed (walking or cycling is faster), say so.
6. Use building names exactly as students use them (Snellius, Gorlaeus, Lipsius, KOG, UB).
"""

# --- Coordinates ---
LOCATIONS = {
    # MAIN UNIVERSITY BUILDINGS
    "leiden_centraal": [52.1664, 4.4818],
    "snellius": [52.1686, 4.4583],
    "gorlaeus": [52.1695, 4.4610],
    "lipsius": [52.1581, 4.4815],
    "kog": [52.1602, 4.4845],
    "university_library": [52.1590, 4.4850],
    "pieterskerk": [52.1591, 4.4890],
    "bio_science_park": [52.1690, 4.4600],
    "wijnhaven": [52.0798, 4.3159],

    # EXTRA KNOWN PLACES SO AI NEVER FAILS
    "leidse_hout": [52.1708, 4.4809],
    "hageneesweg": [52.1521, 4.4963],
    "station_deventerstraatweg": [52.1655, 4.4942],
    "hogewoerd": [52.1565, 4.4948],
}

# --- Real bus stop mapping (Vertrektijd / NL PT stops) ---
# Small, fixed set for Leiden-only scope

STOP_IDS = {
    "leiden_centraal": {
        "stop_id": "NL:S:LeidenCentraal",
        "name": "Leiden Centraal"
    },
    "bio_science_park": {
        "stop_id": "NL:S:LeidenBioSciencePark",
        "name": "Leiden Bio Science Park"
    },
    "snellius": {
        "stop_id": "NL:S:LeidenBioSciencePark",
        "name": "Leiden Bio Science Park"
    },
    "gorlaeus": {
        "stop_id": "NL:S:LeidenBioSciencePark",
        "name": "Leiden Bio Science Park"
    },
    "lipsius": {
        "stop_id": "NL:S:Pieterskerk",
        "name": "Pieterskerk"
    }
}


def get_response(messages):
    try:
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"Error: {e}"

def generate_grounded_bus_answer(routes):
    if not routes:
        return "No GTFS routes found."

    # Keep it simple: show the first 2 options
    top = routes[:2]

    bus_nums = ", ".join(r["route_short_name"] for r in top)
    directions = ", ".join(r["route_long_name"] for r in top)

    return f"""Bus number(s): {bus_nums}
Direction: {directions}
Boarding stop: Leiden Centraal
Exit stop: Leiden, Bio Science Park-Oost
"""



def get_departing_buses(stop_id, max_results=5):
    """
    Fetch real departing buses from Vertrektijd-like API.
    Returns a list of {line, direction, destination}.
    """
    url = "https://api.vertrektijd.info/v1/departures"
    params = {
        "stop_id": stop_id,
        "max": max_results
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()

        buses = []
        for dep in data.get("departures", []):
            buses.append({
                "line": dep.get("line"),
                "direction": dep.get("direction"),
                "destination": dep.get("destination")
            })

        return buses

    except Exception:
        return []


def choose_best_buses(origin_key, destination_key):
    """
    Returns up to 3 real bus options and highlights the best one.
    """
    if origin_key not in STOP_IDS:
        return None

    origin_stop = STOP_IDS[origin_key]
    buses = get_departing_buses(origin_stop["stop_id"])

    if not buses:
        return None

    # Simple heuristic:
    # Prefer buses whose direction mentions destination area
    destination_name = destination_key.replace("_", " ")

    ranked = sorted(
        buses,
        key=lambda b: destination_name.lower() in (b["direction"] or "").lower(),
        reverse=True
    )

    return ranked[:3]



# --- Main App ---
def main():
    st.set_page_config(page_title="LeiGo!", layout="wide", initial_sidebar_state="expanded")

    st.markdown("""
        <style>
            /* 1. HIDE STREAMLIT UI ELEMENTS */
            #MainMenu {visibility: hidden;}
            header {visibility: hidden;}
            footer {visibility: hidden;}
            .stDeployButton {display:none;}

            /* 2. HIDE SCROLLBARS */
            iframe { overflow: hidden !important; border: none !important; }
            ::-webkit-scrollbar { width: 0px; background: transparent; }

            /* 3. MOBILE LAYOUT REVERSE */
            @media (max-width: 768px) {
                div[data-testid="stHorizontalBlock"] {
                    display: flex;
                    flex-direction: column-reverse;
                }
                div[data-testid="column"] {
                    margin-top: 0rem !important;
                    margin-bottom: 1rem !important;
                }
            }

            /* 4. FIX BOTTOM PADDING */
            .block-container {
                padding-top: 1rem !important;
                padding-bottom: 150px !important; 
            }

            /* 5. STICKY CHAT FOOTER */
            div[data-testid="stBottom"] {
                position: fixed;
                bottom: 0;
                left: 0;
                right: 0;
                background-color: #0e1117;
                border-top: 1px solid #333;
                padding: 10px 1rem 15px 1rem;
                z-index: 50; 
                width: 100%;
            }

            div[data-testid="stChatInput"] {
                width: 100% !important;
            }

            /* 6. SIDEBAR Z-INDEX */
            section[data-testid="stSidebar"] {
                z-index: 99999 !important;
                box-shadow: 5px 0 15px rgba(0,0,0,0.5);
            }
            div[data-testid="stSidebarNav"] {
                z-index: 99999 !important;
            }

            @media (prefers-color-scheme: light) {
                div[data-testid="stBottom"] {
                    background-color: #ffffff;
                    border-top: 1px solid #ddd;
                }
            }

            .element-container iframe { width: 100% !important; margin: 0 !important; padding: 0 !important; }
            div[data-testid="stVerticalBlock"] > div:first-child { padding-top: 0px; }
        </style>
    """, unsafe_allow_html=True)

    st.title("LeiGo! 🚌")

    with st.sidebar:
        st.header("Settings")
        mode = st.radio("Interface Mode", ["Text-only", "Multimodal (Text + Map)"])
        if st.button("Clear Chat History"):
            st.session_state.messages = []
            # When clearing, re-initialize with the welcome message
            st.rerun()

    # Initialize state
    if "messages" not in st.session_state or len(st.session_state.messages) == 0:
        st.session_state.messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "assistant", "content": "Hi there! Where would you like to go today?"}
        ]

    if mode == "Multimodal (Text + Map)":
        col1, col2 = st.columns([1, 1.5])

        # --- CHAT (Left) ---
        with col1:
            st.subheader("Chat")
            for msg in st.session_state.messages:
                if msg["role"] != "system":
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])

        # --- MAP (Right) ---
        with col2:
            f = Figure(height=400)
            m = folium.Map(
                location=[52.1601, 4.4970],
                zoom_start=13,
                tiles="OpenStreetMap",
                scrollWheelZoom=True,
                dragging=True
            )
            f.add_child(m)

            # Draw bus route if available
            routes = st.session_state.get("last_routes")

            if routes:
                main_route = routes[0]
                shape_points = get_route_shape_points(main_route["route_id"])

                if shape_points:
                    folium.PolyLine(
                        locations=shape_points,
                        color="blue",
                        weight=4,
                        opacity=0.85,
                        tooltip=f"Bus {main_route['route_short_name']}"
                    ).add_to(m)

            found_locations = []
            last_messages = st.session_state.messages[-3:]
            text_to_scan = " ".join([msg["content"] for msg in last_messages if msg["role"] != "system"]).lower()
            for loc_name, coords in LOCATIONS.items():
                readable_name = loc_name.replace("_", " ")
                # match full name OR any word inside the name
                if readable_name in text_to_scan or any(word in text_to_scan for word in readable_name.split()):
                    folium.Marker(
                        location=coords,
                        popup=readable_name.title()
                    ).add_to(m)
                    found_locations.append(coords)

            if not found_locations:
                # Default city overview
                m.location = [52.1601, 4.4970]
                m.zoom_start = 13
            else:
                # Zoom into the matched location(s)
                lats = [c[0] for c in found_locations]
                lons = [c[1] for c in found_locations]

                if len(found_locations) > 1:
                    m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])
                else:
                    m.location = found_locations[0]
                    m.zoom_start = 15

            st.components.v1.html(f._repr_html_(), height=400, scrolling=False)

        # GLOBAL CHAT INPUT
        if prompt := st.chat_input("Where to?"):
            st.session_state.messages.append({"role": "user", "content": prompt})

            # 🔵 SET ROUTES FOR MAP
            routes = get_routes_leiden_centraal_to_science_campus()
            st.session_state["last_routes"] = routes

            with st.spinner("Planning..."):
                routes = get_routes_leiden_centraal_to_science_campus()
                st.session_state["last_routes"] = routes  # for map
                response_text = generate_grounded_bus_answer(routes)  # for chat

            st.session_state.messages.append({"role": "assistant", "content": response_text})
            st.rerun()


    else:
        st.subheader("Chat")
        for msg in st.session_state.messages:
            if msg["role"] != "system":
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
        if prompt := st.chat_input("Where to?"):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.spinner("Planning..."):
                response_text = get_response(st.session_state.messages)
            st.session_state.messages.append({"role": "assistant", "content": response_text})
            st.rerun()


if __name__ == "__main__":
    main()
