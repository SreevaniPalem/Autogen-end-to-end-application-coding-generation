This application is a Streamlit interface for running a multi-agent development pipeline using Autogen (simulated by a mock function for local testing).

## Python Environment Setup

Windows (PowerShell) -
1. python -m venv venv 
2. .\venv\Scripts\Activate.ps1

macOS / Linux -
1. python3 -m venv venv 
2. source venv/bin/activate

## Installation of dependecies/pacakges

With your environment activated, install the required Python packages using the provided requirements.txt file:

pip install -r requirements.txt

## To run

Place the main application file (app.py), the pipeline file (pipeline_logic.py), and the requirements.txt file in the same directory.
Start the Streamlit application from your terminal:

command - strealit run streamlit_app.py
