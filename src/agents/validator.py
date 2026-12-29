from langchain_core.prompts import PromptTemplate
from src.llm_helper import get_resilient_llm

class ValidatorAgent:
    def __init__(self):
        self.llm = get_resilient_llm(temperature=0.1)
        
    def validate_questions(self, questions: str, difficulty: str, plan: str, exam_details: dict):
        """
        Validates the generated questions against academic standards, total marks, Bloom's alignment,
        uniqueness, and formatting.
        """
        prompt = PromptTemplate(
            input_variables=["questions", "difficulty", "plan", "max_marks", "course_name"],
            template="""You are the Chief Examination Controller and Quality Auditor for University Examinations.

Audit and refine the following examination paper draft.

TARGET PARAMETERS:
- Course: {course_name}
- Difficulty Level: {difficulty}
- Target Total Marks: {max_marks}
- Blueprint:
{plan}

DRAFT QUESTION PAPER:
{questions}

AUDITING CHECKLIST:
1. Content Quality: Are questions unambiguous, grammatically precise, and academically rigorous?
2. Difficulty Check: Does the complexity faithfully reflect the '{difficulty}' level?
3. No Duplicates: Ensure no two questions or sub-questions overlap in concept or phrasing.
4. Marks & Numbering: Check that Part A, Part B, and Part C sum up accurately and follow clean numbering (1..10, 11 a/b OR 12 a/b, 13 a/b OR 14 a/b, 15 OR 16).
5. Blooms & CO Tags: Confirm every question has Blooms Level, CO, PO, and Marks indicated.
6. Summary Tables: Verify that the Revised Bloom's Taxonomy table and Course Outcomes table are accurately populated.
7. Signatures row: Preserve the Course Instructor, Course Coordinator, Module Coordinator, HoD footer.

OUTPUT:
Produce the finalized, polished, fully formatted Question Paper without any audit commentary.
"""
        )
        
        formatted_prompt = prompt.format(
            questions=questions,
            difficulty=difficulty,
            plan=plan,
            max_marks=exam_details.get("max_marks", 60),
            course_name=exam_details.get("course_name", "Course")
        )
        
        response = self.llm.invoke(formatted_prompt)
        return response.content if hasattr(response, "content") else str(response)
