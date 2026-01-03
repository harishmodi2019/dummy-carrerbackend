import google.generativeai as genai
from typing import List, Dict
from dotenv import load_dotenv
import os
import json 

load_dotenv()

class LLMService:
    def __init__(self, key: str = None):
        key = os.getenv("GEMINI_API_KEY")
        genai.configure(api_key=key)
        self.model = genai.GenerativeModel(model_name="models/gemini-1.5-flash")
        # self.model = genai.GenerativeModel(model_name="models/gemini-1.5-flash-lite")


    def analyze_interview(self, qa_pairs: List[Dict[str, str]]) -> str:
        formatted_qa = "\n".join([
            f"Q: {qa['question']}\nA: {qa['answer']}\n"
            for qa in qa_pairs
        ])
        prompt = f"""
You are a career counselor analyzing interview responses from a student. 
Based on the following question-answer pairs, provide comprehensive career guidance.

Interview Responses:
{formatted_qa}
"""
        resp = self.model.generate_content(prompt)
        return resp.text

    def is_valid_answer(self, answer: str) -> bool:
        combined_topic =  "Teaching, Discovery, Nuclear Physics, career goals, personal interests, future aspirations, favorite subjects, dream jobs, values, and skills, Idol or Mentor, Ethics and moral values, soft skills, hobbies, daily life, invention, Imagination, Avdenture Sport, Job culture, Fame, robotics, startup, work culture, Day in a life, dream job,  school, college, uniform like coat, suit, lab coat, creation, coding"
        validation_prompt = (
            "Please answer with 'yes' or 'no'.\n"
            f"Is the following response related to the topic '{combined_topic}'?\n"
            f"Response: {answer}\n"
        )
        resp = self.model.generate_content(validation_prompt)
        return resp.text.strip().lower().startswith("yes")

    def is_valid_followup(self, question: str) -> bool:

        default_context = f"""Related to Career Guidance, schools, colleges and studies."""
        prompt = (
        f"Please answer with 'yes' or 'no'.\n"
        f"{default_context}\n\n"
        f"Is this question a relevant follow-up in that context?\n"
        f"Question: {question}\n"
    )
        resp = self.model.generate_content(prompt)
        return resp.text.strip().lower().startswith("yes")

    def generate_response(self, question: str, max_tokens=20) -> str:
        prompt = f"""
You are a career counselor. Answer the following question in a detailed manner.
Question: {question}
"""
        resp = self.model.generate_content(prompt)
        return resp.text

    def predict_careers(self, qa_pairs: List[Dict[str, str]]) -> List[str]:
        """
        Return a short list (3 items max) of the BEST career options,
        based on the interview QA context.
        """
        formatted = "\n".join([f"Q: {q['question']} A: {q['answer']}" for q in qa_pairs])
        prompt = f"""
You are a career counselor. Based on the following interview responses, 
list the top 3 career options (just the job title, comma-separated).

{formatted}
"""
        resp = self.model.generate_content(prompt)
        text = resp.text.strip()
        items = [item.strip().lstrip("0123456789. ") for item in text.split(",")][:3]
        return items

    def summarize_work_items(self, qa_pairs: List[Dict[str, str]]) -> str:
        """
        What should the student work on: a one‑paragraph summary,
        with internal newlines separating key bullet ideas.
        """
        formatted = "\n".join([f"Q: {q['question']} A: {q['answer']}" for q in qa_pairs])
        prompt = f"""
You are a career counselor. From these interview responses, 
write a SHORT paragraph describing what the student should work on. 
Then on new lines, list up to 3 bullet-point action items.
        
{formatted}
"""
        resp = self.model.generate_content(prompt)
        return resp.text.strip()

    def create_roadmap(self, qa_pairs: List[Dict[str, str]]) -> str:
        """
        A concise roadmap paragraph, then newline-separated steps.
        """
        formatted = "\n".join([f"Q: {q['question']} A: {q['answer']}" for q in qa_pairs])
        prompt = f"""
You are a career counselor. Based on this context, 
give a roadmap for the student's first 3–6 months of preparation.
Write one short paragraph, then list each step on its own line.
        
{formatted}
"""
        resp = self.model.generate_content(prompt)
        return resp.text.strip()

    def final_conclusion(self, qa_pairs: List[Dict[str, str]]) -> str:
        """
        A brief, uplifting conclusion paragraph.
        """
        formatted = "\n".join([f"Q: {q['question']} A: {q['answer']}" for q in qa_pairs])
        prompt = f"""
You are a student career counselor. 
Write a brief, motivating conclusion based on these interview Q&A:
        
{formatted}
"""
        resp = self.model.generate_content(prompt)
        return resp.text.strip()

    def extract_keyword_scores(self, qa_pairs: List[Dict[str, str]]) -> Dict[str, int]:
        """
        Extracts major keywords from user answers and assigns a rough relevance percentage to each.
        Output format: { 'Engineering': 85, 'Creativity': 70, ... }
        """
        text = " ".join([qa["answer"] for qa in qa_pairs])
        prompt = f"""
        You are an expert career guidance assistant.

        From the following student responses, extract the most relevant keywords related to career paths, skills, subjects, or interests. 
        Assign a relevance score out of 100 for each based on how strongly the student expressed them.

        Respond ONLY in raw JSON format without any explanations or code block markers like ```json.

        Example format:
        {{ "Engineering": 85, "Creativity": 70 }}

        Student Answers:
        {text}
        """
        try:
            resp = self.model.generate_content(prompt)
            cleaned = resp.text.strip()
            print("Raw keyword response from model:", cleaned)

            if cleaned.startswith("```json"):
                cleaned = cleaned[7:]
            if cleaned.startswith("```"):
                cleaned = cleaned[3:]
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]

            cleaned = cleaned.strip()

            return json.loads(cleaned)
        except Exception as e:
            print("Keyword extraction failed:", e)
            return {"error": "Keyword extraction failed", "details": str(e)}




