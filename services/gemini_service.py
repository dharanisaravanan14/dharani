import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-2.5-flash")

def explain_pooja(pooja, user_problem):
    """
    Generates spiritual + logical explanation for why a pooja is recommended
    """

    prompt = f"""
You are a knowledgeable Hindu priest.

User problem:
{user_problem}

Recommended Pooja:
{pooja['pooja_name']}

Problem Addressed:
{pooja['problem_addressed']}

Benefits:
{', '.join(pooja['benefits'])}

Astrological Context:
{pooja.get('astrological_context', 'Not specified')}

Explain in simple, calm, spiritual language:
- Why this pooja is suitable for the user
- How it helps spiritually and mentally
- Avoid technical astrology jargon
- Keep it within 5–6 sentences
"""

    response = model.generate_content(prompt)
    return response.text.strip()
