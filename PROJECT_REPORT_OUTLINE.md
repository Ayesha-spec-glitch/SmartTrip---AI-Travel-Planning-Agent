# SmartTrip — Project Report Outline

## 1. Abstract
SmartTrip is an AI-powered travel planning assistant that uses a Large Language Model and a tool-using agent workflow to help users plan trips. It can interpret natural-language requests, retrieve destination and attraction information, check short-range weather, validate estimated budgets and revise plans through conversation.

## 2. Problem Statement
Travel planning requires users to gather information from multiple sources and manually reconcile preferences, time, budget and destination constraints. SmartTrip aims to simplify this process through a conversational AI agent.

## 3. Objectives
- Understand travel requests written in natural language.
- Use tools to retrieve destination, attraction and weather information.
- Generate practical day-by-day itineraries.
- Validate expense estimates against a stated budget.
- Retain context during a conversation so users can revise their plans.

## 4. Scope
The prototype supports destination lookup and attraction search for many locations represented in OpenStreetMap, plus a three-day weather forecast where Open-Meteo has coverage. It does not make reservations or guarantee live prices.

## 5. Technologies
Python, Flask, HTML, CSS, JavaScript, LangGraph, LangChain, Gemini, OpenStreetMap, Nominatim, Overpass API and Open-Meteo.

## 6. AI Concepts
- Large Language Models
- Natural Language Processing
- Agentic tool calling
- ReAct-style observe/act loop
- Stateful conversational workflow
- Constraint checking through a deterministic budget-validation tool

## 7. Architecture
Browser → Flask API → LangGraph assistant node → Gemini model → tool calls → tool results → assistant response → browser.

## 8. Tools
- find_destination: geocodes a destination.
- search_attractions: retrieves mapped attractions.
- get_weather: retrieves a short-range forecast.
- validate_budget: totals expense categories and checks the budget.

## 9. Testing
Test destination lookup, attraction search, weather retrieval, budget within/over budget, follow-up itinerary changes, missing inputs and API failure cases.

## 10. Limitations and Future Work
Add persistent user accounts, saved trips, route optimization, verified hotel/flight pricing, multilingual support, accessibility filters and deployment security.
