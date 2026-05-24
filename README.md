# Adaptive Educational Chatbot

An AI-powered pedagogical chatbot that adapts its explanations and exercises to each student's level and learning pace.

## Features
- Adaptive difficulty based on student performance
- Automatic exercise generation with LaTeX rendering
- Personalized feedback and hints
- Subject support: Mathematics, Physics, Chemistry
- Progress tracking per session

## Tech Stack
- Python 3.10+
- OpenAI / Ollama (LLaMA) API
- LaTeX rendering via MathJax
- Streamlit UI
- JSON-based session state

## Setup
```bash
pip install -r requirements.txt
streamlit run app.py
```

## How it works
1. Student selects subject and self-assessed level (beginner/intermediate/advanced)
2. Chatbot generates an initial diagnostic exercise
3. Based on response quality, difficulty adapts up or down
4. Each session produces a performance report
