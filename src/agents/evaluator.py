from langchain_core.messages import SystemMessage, HumanMessage
from src.llm_helper import get_resilient_llm

class StudentEvaluatorAgent:
    """Agent to grade student answer submissions against generated point-wise mark rubrics."""

    def __init__(self):
        self.llm = get_resilient_llm(temperature=0.2)

    def evaluate_answers(self, student_name: str, roll_no: str, question_paper_text: str, model_answer_key_text: str, student_submission_text: str) -> str:
        system_prompt = """You are an Autonomous Engineering Faculty Evaluator and Chief Examiner for K.S. Rangasamy College of Technology.
Your task is to thoroughly grade a student's examination submission against the official Model Answer Key and Point-wise Rubric.

Evaluation Standards:
1. Compare each student answer against the model solution and rubric mark breakdown (e.g., 1 mark for definition, 2 marks for diagram, 2 marks for derivation).
2. Award realistic marks strictly within the maximum marks allocated per question.
3. Provide constructive, transparent feedback for each question:
   - Marks Awarded: X / Max Marks
   - Key Strengths: What the student explained correctly.
   - Areas for Improvement: Missing steps, formulas, or conceptual errors.
4. Provide an Executive Evaluation Summary at the top:
   - Student Name & Roll Number
   - Total Marks Scored / Total Maximum Marks
   - Percentage & Letter Grade (e.g., O, A+, A, B+, B, RA)
   - Bloom's Level Performance Analysis (performance in Remember vs Apply questions).
5. Output everything in professional, structured Markdown suitable for faculty audit and student review.
"""

        user_content = f"""STUDENT DETAILS:
- Name: {student_name if student_name else "Student"}
- Roll / Reg No: {roll_no if roll_no else "N/A"}

QUESTION PAPER:
{question_paper_text[:4000]}

MODEL ANSWER KEY & POINT-WISE RUBRIC:
{model_answer_key_text[:6000]}

STUDENT'S SUBMITTED ANSWERS:
{student_submission_text}

Please generate the complete, rigorous question-by-question grading and evaluation report."""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_content)
        ]

        response = self.llm.invoke(messages)
        return response.content if hasattr(response, "content") else str(response)
