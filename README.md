# COREP Reporting Assistant

LLM-powered PRA COREP C01.00 Own Funds reporting prototype. Takes natural language questions about regulatory capital, retrieves relevant PRA Rulebook context, and generates structured template outputs with a full audit trail.

## Screenshots

### Light Mode
![Light Mode](data/image.png)

### Dark Mode
![Dark Mode](data/screenshot2.png)

## Features

- 🔍 **Regulatory Knowledge Base** - PRA Rulebook excerpts, COREP instructions
- 🤖 **LLM Processing** - Groq/Llama for structured output generation
- 📊 **Interactive Charts** - Capital composition and ratio visualizations
- ✅ **Validation Engine** - Consistency, completeness, and ratio checks
- 📋 **Audit Trail** - Full regulatory justification for each field
- 📄 **PDF Export** - Professional print-ready reports

## Architecture

```
User Query → Retrieval Engine → LLM (Groq/Llama) → Template Mapper → Validation → C01.00 Template
```

## Quick Start

```bash
# Install dependencies
cd backend
pip install -r requirements.txt

# Set API key (or use default)
set GROQ_API_KEY=your_key_here

# Run server
python main.py

# Open http://localhost:8000
```

## Project Structure

```
corep-assistant/
├── backend/
│   ├── main.py           # FastAPI endpoints
│   ├── retrieval.py      # PRA Rulebook search
│   ├── llm_processor.py  # Groq/Llama integration
│   ├── template_mapper.py # C01.00 mapping + calculations
│   └── validation.py     # Regulatory validation rules
├── frontend/
│   ├── index.html        # Three-panel UI
│   ├── styles.css        # Professional styling
│   └── app.js            # Charts + API integration
└── data/
    ├── pra_rulebook.json     # Regulatory knowledge
    ├── corep_instructions.json
    └── c01_schema.json       # Template schema
```

## Sample Scenarios

1. **Basic CET1**: `Bank has £500M shares, £50M premium, £200M retained earnings`
2. **Goodwill Deduction**: `£600M instruments, £100M premium, £300M earnings, £80M goodwill`
3. **Full Capital**: `CET1 components + £100M AT1 CoCos + £150M T2 subordinated debt`

## Tech Stack

- **Backend**: Python, FastAPI, Groq SDK
- **Frontend**: HTML, CSS, JavaScript, Chart.js
- **LLM**: Llama 4 Scout via Groq API

## License

MIT
