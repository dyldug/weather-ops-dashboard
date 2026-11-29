# Weather Ops Dashboard

A weather dashboard that starts as a Vue frontend and will evolve into a containerized, monitored DevOps project.

## Current phase

Phase 1 is complete: The application uses mock weather data to practice Vue state, form handling, validation, loading, and error states.

Phase 1 is complete: The application now uses Open-Meteo API to send back real time data, via the backend that is built upon Python with FastAPI.

## Current features

- Search for a city
- Client-side validation for an empty search
- Simulated loading state
- Simulated error state when searching for `error`
- Mock temperature, weather condition, wind, and humidity data

## Run locally

Requirements:

- Node.js
- npm

Install dependencies:

```bash
npm install


## Run the backend locally

Create and activate the Python virtual environment the first time:

```bash
python3 -m venv backend/.venv
source backend/.venv/bin/activate
```

## Install backend dependencies:

```bash
pip install -r backend/requirements.txt
```

## Start the FastAPI development server:

```bash
fastapi dev backend/main.py --port 8000
```


Useful backend URLs:
- Health check: http://127.0.0.1:8000/health
- API documentation: http://127.0.0.1:8000/docs
- Weather endpoint: http://127.0.0.1:8000/api/weather?city=Ashdod
Frontend configuration
Create .env.local from the safe example:

```bash
cp .env.example .env.local
```

VITE_API_BASE_URL tells Vue where the FastAPI backend is running.
Do not commit .env.local. It is local machine configuration.
Run tests
With the virtual environment activated:

