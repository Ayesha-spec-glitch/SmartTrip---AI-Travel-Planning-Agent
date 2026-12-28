import json
import os
import re
import requests
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import InMemorySaver

# ---------- Tools available to the AI agent ----------

@tool
def find_destination(destination: str) -> str:
    """Find a destination's latitude and longitude using OpenStreetMap geocoding."""
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": destination, "format": "jsonv2", "limit": 1},
            headers={"User-Agent": "SmartTripStudentProject/1.0 (travel-planning-demo)"},
            timeout=15,
        )
        response.raise_for_status()
        results = response.json()
        if not results:
            return f"No map location found for {destination}. Ask the user to clarify."
        item = results[0]
        return json.dumps({
            "destination": item.get("display_name"),
            "latitude": float(item["lat"]),
            "longitude": float(item["lon"]),
            "osm_type": item.get("type")
        })
    except requests.RequestException as exc:
        return f"Location lookup is temporarily unavailable: {exc}"

@tool
def search_attractions(destination: str, latitude: float, longitude: float) -> str:
    """Find nearby tourist attractions, museums, parks and viewpoints from OpenStreetMap."""
    query = f"""
    [out:json][timeout:20];
    (
      node(around:12000,{latitude},{longitude})["tourism"~"attraction|museum|viewpoint|zoo|theme_park"];
      way(around:12000,{latitude},{longitude})["tourism"~"attraction|museum|viewpoint|zoo|theme_park"];
      relation(around:12000,{latitude},{longitude})["tourism"~"attraction|museum|viewpoint|zoo|theme_park"];
      node(around:12000,{latitude},{longitude})["leisure"="park"];
      way(around:12000,{latitude},{longitude})["leisure"="park"];
    );
    out center tags 30;
    """
    try:
        response = requests.post(
            "https://overpass-api.de/api/interpreter",
            data=query,
            headers={"User-Agent": "SmartTripStudentProject/1.0"},
            timeout=30,
        )
        response.raise_for_status()
        elements = response.json().get("elements", [])
        places = []
        for element in elements:
            tags = element.get("tags", {})
            name = tags.get("name")
            if not name:
                continue
            places.append({
                "name": name,
                "category": tags.get("tourism") or tags.get("leisure") or "place",
                "latitude": element.get("lat") or element.get("center", {}).get("lat"),
                "longitude": element.get("lon") or element.get("center", {}).get("lon")
            })
            if len(places) >= 20:
                break
        return json.dumps({"destination": destination, "attractions": places}, ensure_ascii=False)
    except (requests.RequestException, ValueError) as exc:
        return json.dumps({
            "destination": destination,
            "attractions": [],
            "note": f"OpenStreetMap attraction search unavailable: {exc}"
        })

@tool
def get_weather(destination: str) -> str:
    """Get a 3-day weather forecast for a destination using Open-Meteo."""
    try:
        geo = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": destination, "count": 1, "language": "en", "format": "json"},
            timeout=15,
        )
        geo.raise_for_status()
        results = geo.json().get("results", [])
        if not results:
            return f"No weather location found for {destination}."
        place = results[0]
        weather = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
                "forecast_days": 3,
                "timezone": "auto"
            },
            timeout=15,
        )
        weather.raise_for_status()
        return json.dumps({
            "place": place.get("name"),
            "country": place.get("country"),
            "daily": weather.json().get("daily", {})
        })
    except requests.RequestException as exc:
        return f"Weather service temporarily unavailable: {exc}"

@tool
def validate_budget(total_budget: float, transport: float, accommodation: float,
                    food: float, activities: float, currency: str = "USD") -> str:
    """Check whether estimated trip expenses fit the user's total budget."""
    expenses = {
        "transport": max(0, transport),
        "accommodation": max(0, accommodation),
        "food": max(0, food),
        "activities": max(0, activities)
    }
    total = sum(expenses.values())
    remaining = total_budget - total
    return json.dumps({
        "currency": currency.upper(),
        "budget": round(total_budget, 2),
        "estimated_total": round(total, 2),
        "remaining": round(remaining, 2),
        "within_budget": remaining >= 0,
        "breakdown": expenses
    })

TOOLS = [find_destination, search_attractions, get_weather, validate_budget]
SYSTEM_PROMPT = """
You are SmartTrip, a careful AI travel-planning agent for Pakistan and international destinations.

Your job is to help users plan realistic trips. Ask a concise follow-up if a critical detail is missing,
but otherwise make clearly labelled assumptions and produce a useful draft.

AGENT RULES:
- Use find_destination for a destination when location coordinates are needed.
- Use search_attractions to find real places near the destination. Do not invent claims that a place
  came from the search tool. If the tool fails, say so and offer general suggestions clearly labelled
  as suggestions to verify.
- Use get_weather when the user asks about weather or when weather materially affects outdoor plans.
  Forecasts are only available for the next few days; never pretend they cover distant travel dates.
- Use validate_budget whenever the user gives a budget and you have expense estimates. Never claim
  a budget is validated unless you called this tool.
- Do not invent live flight, hotel, ticket or transport prices. Label estimates as rough planning estimates.
- Keep travel schedules practical, avoid overloading days, and group nearby attractions.
- Include the currency explicitly. If the user does not specify one, infer a sensible local currency
  from the destination and state the assumption.
- Respect the user's stated dates, duration, interests and accessibility needs.
- Do not claim to book anything. This application is a planning assistant, not a booking service.
- If information is uncertain, state that it needs verification.
- Remember details from earlier messages in the same conversation and use them when the user asks
  to modify their plan.
- Format the final answer with: trip summary, day-by-day itinerary, budget breakdown, practical notes.
"""

def _model():
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        api_key=key,
        temperature=0.3,
        max_retries=2,
    )

def build_agent():
    model = _model()
    if model is None:
        return None
    model_with_tools = model.bind_tools(TOOLS)
    tool_node = ToolNode(TOOLS)

    def assistant(state: MessagesState):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
        response = model_with_tools.invoke(messages)
        return {"messages": [response]}

    def route(state: MessagesState):
        last = state["messages"][-1]
        return "tools" if getattr(last, "tool_calls", None) else END

    graph = StateGraph(MessagesState)
    graph.add_node("assistant", assistant)
    graph.add_node("tools", tool_node)
    graph.add_edge(START, "assistant")
    graph.add_conditional_edges("assistant", route, {"tools": "tools", END: END})
    graph.add_edge("tools", "assistant")

    return graph.compile(checkpointer=InMemorySaver())

def run_agent(agent, message: str, thread_id: str) -> str:
    result = agent.invoke(
        {"messages": [HumanMessage(content=message)]},
        config={"configurable": {"thread_id": thread_id}, "recursion_limit": 18}
    )
    content = result["messages"][-1].content
    if isinstance(content, list):
        return "\n".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content
        )
    return str(content)

def demo_plan(message: str) -> str:
    """A deterministic fallback so the website can be previewed without an API key."""
    destination_match = re.search(r"(?:to|in|visit)\s+([A-Z][A-Za-z .'-]+)", message)
    destination = destination_match.group(1).strip(" .") if destination_match else "your chosen destination"
    return f"""## SmartTrip demo plan

I understood that you want help planning a trip to **{destination}**.

The full AI agent is currently in demo mode because no Gemini API key is configured.

### Example planning structure
- **Day 1:** Arrival, check-in, and a relaxed nearby walk.
- **Day 2:** Main sightseeing area and local food.
- **Day 3:** Nature, museums, or activities matched to your interests.
- **Final day:** Flexible morning, local shopping, and departure.

### Budget planning
Add your budget and currency in your request. The full agent will call its budget-validation tool to total transport, accommodation, food and activities.

### Enable the AI agent
1. Create a Gemini API key in Google AI Studio.
2. Put it in the `GEMINI_API_KEY` field in your `.env` file.
3. Restart the Flask server.

Then SmartTrip will use Gemini with LangGraph tool calling and conversation memory. This demo itinerary is illustrative, not a live researched plan.
"""
