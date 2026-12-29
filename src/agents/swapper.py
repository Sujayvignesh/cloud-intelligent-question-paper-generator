from langchain_core.messages import SystemMessage, HumanMessage
from src.llm_helper import get_resilient_llm

class QuestionSwapperAgent:
    """Agent to generate 3 balanced alternative questions for a specific question number and OBE constraints."""

    def __init__(self):
        self.llm = get_resilient_llm(temperature=0.3)

    def suggest_alternatives(self, course_name: str, course_code: str, target_qno: str, current_question_text: str, blooms_level: str, co: str, po: str, marks: int, context_notes: str = "") -> str:
        system_prompt = f"""You are a Senior Autonomous Engineering Examination Question Paper Setter for K.S. Rangasamy College of Technology.
Your task is to provide 3 distinct, high-quality ALTERNATIVE QUESTIONS for:
- Course: {course_code} - {course_name}
- Target Question Number: {target_qno}
- Target Marks: {marks} Marks
- Target Bloom's Level: {blooms_level} (Remember / Understand / Apply / Analyze / Evaluate / Create)
- Target Course Outcome: {co}
- Target Program Outcome: {po}

Rules:
1. Generate exactly 3 distinct alternative questions labeled Option 1, Option 2, and Option 3.
2. Each option MUST strictly match the exact {marks} Marks, Bloom's Level '{blooms_level}', and Course Outcome '{co}'.
3. Include real-world engineering context, mathematical formulas, or code snippets if relevant to the subject.
4. Output in clean Markdown format with a brief 1-line justification of why it fits the Bloom's taxonomy level.
"""

        user_content = f"""Current Question:
"{current_question_text}"

Reference Syllabus / Notes Context:
{context_notes[:3000] if context_notes else "General Standard Autonomous Engineering Syllabus for this course."}

Please generate 3 high-quality alternatives now."""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_content)
        ]

        response = self.llm.invoke(messages)
        return response.content if hasattr(response, "content") else str(response)
