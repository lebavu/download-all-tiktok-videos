#!/bin/bash

# Activate virtual environment
source venv/bin/activate

# Start API server
uvicorn api:app --reload --host 0.0.0.0 --port 8000

