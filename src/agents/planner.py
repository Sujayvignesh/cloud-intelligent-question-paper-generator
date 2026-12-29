from langchain_core.prompts import PromptTemplate
from src.llm_helper import get_resilient_llm

class PlannerAgent:
    def __init__(self):
        self.llm = get_resilient_llm(temperature=0.3)
        
    def create_plan(self, exam_details: dict, difficulty: str, reference_format: str = ""):
        """
        Creates a question distribution blueprint adhering to the university examination format.
        """
        subject = exam_details.get("course_name", "") or exam_details.get("subject", "Course")
        course_code = exam_details.get("course_code", "")
        programme = exam_details.get("programme_branch", "B.E (CSE)")
        semester = exam_details.get("semester", "VII")
        total_marks = exam_details.get("max_marks", 60)
        assessment = exam_details.get("assessment_type", "Continuous Assessment Test - I")

        prompt = PromptTemplate(
            input_variables=["subject", "course_code", "programme", "semester", "assessment", "total_marks", "difficulty", "reference_format"],
            template="""You are an expert Academic Examination Controller and Blueprint Planner.

Create a detailed question paper blueprint adhering strictly to academic examination standards (autonomous college / university pattern).

EXAM DETAILS:
- Programme & Branch: {programme}
- Semester: {semester}
- Course Code & Name: {course_code} {subject}
- Assessment Type: {assessment}
- Maximum Marks: {total_marks}
- Difficulty Level: {difficulty}

REFERENCE FORMAT / GUIDELINES:
{reference_format}

EXAMINATION STRUCTURE REQUIREMENTS:
1. Header Structure:
   Include Programme & Branch, Semester, Course Code & Name, Maximum Marks, Assessment Type, Date, Duration and Time.
   
2. Sections Breakdown for {total_marks} Marks:
   - For a standard 60 Marks Paper:
     * PART-A (Answer ALL questions): 10 questions x 2 marks = 20 Marks (Q1 to Q10).
     * PART-B (Answer ALL Questions with Internal Choice 'OR'): 2 questions x 16 marks = 32 Marks.
       - Q11: a) [8 Marks] + b) [8 Marks]  (OR)  Q12: a) [8 Marks] + b) [8 Marks]
       - Q13: a) [8 Marks] + b) [8 Marks]  (OR)  Q14: a) [8 Marks] + b) [8 Marks]
     * PART-C (Answer ALL Questions with Internal Choice 'OR'): 1 question x 8 marks = 8 Marks.
       - Q15: [8 Marks]  (OR)  Q16: [8 Marks]
     * Total = 20 + 32 + 8 = 60 Marks.
   - If Total Marks is different from 60, scale Part A, Part B, and Part C proportionally so the sum equals {total_marks}.

3. Mapping Attributes for EVERY Question:
   - Blooms Level: Re (Remember), Un (Understand), Ap (Apply), An (Analyse), Ev (Evaluate), Cr (Create).
   - Difficulty Level ({difficulty}) guidance:
     * Easy: More Re and Un (e.g. 50% Re, 40% Un, 10% Ap).
     * Medium: Balanced Re, Un, Ap (e.g. 35% Re, 45% Un, 20% Ap/An).
     * Hard: Higher cognitive levels (e.g. 20% Re, 40% Un, 30% Ap, 10% An/Ev).
   - Course Outcomes: CO1, CO2, CO3 (aligned with topics).
   - Program Outcomes: PO 1, 2.

4. Revised Bloom's Taxonomy Summary Table blueprint.
5. Course Outcomes (CO) Summary Table blueprint.

Output the structured blueprint clearly, specifying exact question count, marks distribution, and Bloom's/CO allocation.
"""
        )
        
        formatted_prompt = prompt.format(
            subject=subject,
            course_code=course_code,
            programme=programme,
            semester=semester,
            assessment=assessment,
            total_marks=total_marks,
            difficulty=difficulty,
            reference_format=reference_format or "Standard university OBE format with Part A (10x2), Part B (2x16 with OR), Part C (1x8 with OR), Bloom's level, CO, PO, and Marks."
        )
        
        response = self.llm.invoke(formatted_prompt)
        return response.content if hasattr(response, "content") else str(response)
