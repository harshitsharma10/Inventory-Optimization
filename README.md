# Inventory Optimization AI Agent

Build a Python-based Inventory Optimization AI Agent that analyzes mock inventory data (CSV), applies rule-based decision logic, and uses a local Ollama LLM to generate plain-language explanations and reorder recommendations.

## Prerequisites
- Python 3.10+
- Ollama installed with `llama3` pulled and running locally (default: http://localhost:11434).

## Setup
1. Install dependencies: `pip install -r requirements.txt`
2. Start the local Ollama instance (ensure `ollama run llama3` or similar is active).
3. Run the application: `streamlit run app.py`

## Usage
- **Upload Data:** Use the sidebar to upload a CSV file or proceed with the default synthetic data.
- **Select Model:** Choose your preferred Ollama model (e.g., `llama3` or `mistral`).
- **Analyze:** Click "Analyze Inventory" to trigger the rules engine and LLM explanations for each SKU.

## Configuration
To modify decision thresholds, multipliers, or escalation rules, edit `rules_config.json`. The rules engine dynamically reads from this file.

## Disclaimer
This recommendation toolkit is AI-generated for planning support only and should be reviewed by a human before any action or financial commitment is taken.
