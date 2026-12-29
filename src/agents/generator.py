from langchain_core.prompts import PromptTemplate
from src.llm_helper import get_resilient_llm

class QuestionGeneratorAgent:
    def __init__(self):
        self.llm = get_resilient_llm(temperature=0.3)
        
    def generate_questions(self, exam_details: dict, topics: str, plan: str, context: str, difficulty: str, selected_cos: list = None, parts_config: dict = None, set_label: str = ""):
        """
        Generates a comprehensive university-standard question paper strictly adhering to the
        configured number of parts (e.g. 2 Parts: Part A & B, or 3 Parts: Part A, B & C)
        and mark allocations. Supports Set A / Set B variations.
        """
        if not selected_cos:
            selected_cos = ["CO1", "CO2"]

        if not parts_config:
            parts_config = {
                "num_parts": 2,
                "part_a_q_count": 10,
                "part_a_marks_per_q": 2,
                "part_a_total": 20,
                "part_b_q_count": 4,
                "part_b_marks_per_q": 10,
                "part_b_total": 40,
                "part_c_q_count": 1,
                "part_c_marks_per_q": 8,
                "part_c_total": 8
            }

        num_parts = parts_config.get("num_parts", 2)
        pa_count = parts_config.get("part_a_q_count", 10)
        pa_marks = parts_config.get("part_a_marks_per_q", 2)
        pa_total = parts_config.get("part_a_total", pa_count * pa_marks)

        pb_count = parts_config.get("part_b_q_count", 4 if num_parts == 2 else 2)
        pb_marks = parts_config.get("part_b_marks_per_q", 10 if num_parts == 2 else 16)
        pb_total = parts_config.get("part_b_total", pb_count * pb_marks)

        pc_count = parts_config.get("part_c_q_count", 1)
        pc_marks = parts_config.get("part_c_marks_per_q", 8)
        pc_total = parts_config.get("part_c_total", pc_count * pc_marks)

        programme = exam_details.get("programme_branch", "B.E & Computer Science and Engineering")
        semester = exam_details.get("semester", "VI")
        course_code = exam_details.get("course_code", "60 CS E21")
        course_name = exam_details.get("course_name", "Generative AI")
        max_marks = exam_details.get("max_marks", pa_total + pb_total + (pc_total if num_parts == 3 else 0))
        base_assessment = exam_details.get("assessment_type", "Continuous Assessment Test I")
        assessment = f"{base_assessment} ({set_label})" if set_label else base_assessment
        exam_date = exam_details.get("exam_date", "")
        duration = exam_details.get("duration_time", "2:00 Hrs (10:00 AM to 12:00 Noon)")
        co_list_str = ", ".join(selected_cos)

        # Extract department abbreviation from programme
        dept = "CSE"
        if "IT" in programme or "Information Technology" in programme:
            dept = "IT"
        elif "ECE" in programme or "Electronics" in programme:
            dept = "ECE"
        elif "EEE" in programme or "Electrical" in programme:
            dept = "EEE"
        elif "Mech" in programme:
            dept = "MECH"
        elif "Civil" in programme:
            dept = "CIVIL"
        elif "AIDS" in programme or "AI" in programme or "Data Science" in programme:
            dept = "AI & DS"

        # Build parts instructions and template based on num_parts
        if num_parts == 3:
            part_b_start = pa_count + 1
            part_c_start = pa_count + pb_count + 1
            
            part_structure_instructions = f"""
1. PART A: {pa_count} compulsory questions (Q1 to Q{pa_count}), each {pa_marks} marks ({pa_count}x{pa_marks}={pa_total} Marks).
2. PART B: {pb_count} optional choice question sets with centered **OR** separation ({pb_count * 2} questions total, student answers {pb_count} questions).
   - Format each choice pair with a centered `| | **OR** | | | | |` row:
     * First option: `{part_b_start}. a.` with {pb_marks} marks
     * Centered separator row: `| | **OR** | | | | |`
     * Second option: `{part_b_start}. b.` with {pb_marks} marks
   - Total to answer: {pb_count} questions = {pb_total} Marks.
3. PART C: {pc_count} optional choice question set with centered **OR** separation ({pc_count * 2} questions total, student answers {pc_count} question).
   - First option: `{part_c_start}. a.` with {pc_marks} marks
   - Centered separator row: `| | **OR** | | | | |`
   - Second option: `{part_c_start}. b.` with {pc_marks} marks
   - Total to answer: {pc_count} question = {pc_total} Marks.
Total Exam Marks: {pa_total + pb_total + pc_total} Marks.
"""
            part_sections_template = f"""
| PART A (Answer ALL questions) | {pa_count}x{pa_marks}={pa_total} Marks |
|---|---|

| S.No | Question | Blooms Level | CO | PO | Marks |
|---|---|---|---|---|---|
(Generate exactly {pa_count} questions from 1 to {pa_count}, each {pa_marks} marks, covering [{co_list_str}])

| PART B (Answer ALL questions) | {pb_count}x{pb_marks}={pb_total} Marks |
|---|---|

| S.No. | Question | Blooms Level | CO | PO | Marks |
|---|---|---|---|---|---|
| {part_b_start}. a. | [Question {part_b_start}a text] | [Blooms] | [CO] | [PO] | {pb_marks} |
| | **OR** | | | | |
| {part_b_start}. b. | [Question {part_b_start}b text] | [Blooms] | [CO] | [PO] | {pb_marks} |
(Generate {pb_count} pairs from {part_b_start} to {part_b_start + pb_count - 1}, each pair separated by `| | **OR** | | | | |` with {pb_marks} marks each)

| PART C (Answer ALL questions) | {pc_count}x{pc_marks}={pc_total} Marks |
|---|---|

| S.No. | Question | Blooms Level | CO | PO | Marks |
|---|---|---|---|---|---|
| {part_c_start}. a. | [Application / Case Study question {part_c_start}a] | [Blooms] | [CO] | [PO] | {pc_marks} |
| | **OR** | | | | |
| {part_c_start}. b. | [Application / Case Study question {part_c_start}b] | [Blooms] | [CO] | [PO] | {pc_marks} |
(Generate {pc_count} pair(s) from {part_c_start} to {part_c_start + pc_count - 1}, separated by `| | **OR** | | | | |` with {pc_marks} marks each)
"""
        else:
            # 2 Parts (Part A and Part B)
            part_b_start = pa_count + 1
            part_structure_instructions = f"""
1. PART A: {pa_count} compulsory questions (Q1 to Q{pa_count}), each {pa_marks} marks ({pa_count}x{pa_marks}={pa_total} Marks).
2. PART B: {pb_count} optional choice question sets with centered **OR** separation ({pb_count * 2} questions total, student answers {pb_count} questions).
   - Format each choice pair with a centered `| | **OR** | | | | |` row:
     * First option: `{part_b_start}. a.` with {pb_marks} marks
     * Centered separator row: `| | **OR** | | | | |`
     * Second option: `{part_b_start}. b.` with {pb_marks} marks
   - Total to answer: {pb_count} questions = {pb_total} Marks.
Total Exam Marks: {pa_total + pb_total} Marks.
(Do NOT generate Part C).
"""
            part_sections_template = f"""
| PART A (Answer ALL questions) | {pa_count}x{pa_marks}={pa_total} Marks |
|---|---|

| S.No | Question | Blooms Level | CO | PO | Marks |
|---|---|---|---|---|---|
(Generate exactly {pa_count} questions from 1 to {pa_count}, each {pa_marks} marks, covering [{co_list_str}])

| PART B (Answer ALL questions) | {pb_count}x{pb_marks}={pb_total} Marks |
|---|---|

| S.No. | Question | Blooms Level | CO | PO | Marks |
|---|---|---|---|---|---|
| {part_b_start}. a. | [Question {part_b_start}a text] | [Blooms] | [CO] | [PO] | {pb_marks} |
| | **OR** | | | | |
| {part_b_start}. b. | [Question {part_b_start}b text] | [Blooms] | [CO] | [PO] | {pb_marks} |
(Generate {pb_count} pairs from {part_b_start} to {part_b_start + pb_count - 1}, each pair separated by `| | **OR** | | | | |` with {pb_marks} marks each)
"""

        prompt = PromptTemplate(
            input_variables=[
                "programme", "semester", "course_code", "course_name", "max_marks",
                "assessment", "exam_date", "duration", "difficulty", "co_list_str",
                "dept", "context", "part_structure_instructions", "part_sections_template"
            ],
            template="""You are a Senior University Examination Paper Setter for Autonomous Engineering Institutions following Outcome-Based Education (OBE).

Generate a complete, high-quality, professional examination question paper for {course_code} & {course_name} strictly matching the institutional format and configured parts structure.

SELECTED COURSE OUTCOMES (COs) FOR THIS EXAM:
Target COs to assess: [{co_list_str}]

CONFIGURED QUESTION PAPER PARTS STRUCTURE:
{part_structure_instructions}

CRITICAL RULES:
1. The question paper MUST ONLY be generated from and mapped to the selected Course Outcomes: [{co_list_str}].
2. Strictly follow the configured Parts structure above.
3. Every question row MUST have columns: | S.No | Question | Blooms Level | CO | PO | Marks |
   - 'Blooms Level' values: Re (Remember), Un (Understand), Ap (Apply), An (Analyze).
   - 'CO' values: ONLY from [{co_list_str}].
   - 'PO' values: 1, 1,2, or 2.
4. Summary Tables:
   - Blooms Level Summary Table: Remember (Re), Understand (Un), Apply (Ap), Total.
   - Course Outcomes Summary Table: Q.No. list | CO (with detailed outcome description) | Mark.
5. Signatures: Course Instructor | Course Coordinator | Module Coordinator | HoD / {dept}.

EXAM DETAILS:
- Programme & Branch: {programme}
- Semester: {semester}
- Course Code & Name: {course_code}&{course_name}
- Maximum Marks: {max_marks}
- Assessment: {assessment}
- Date: {exam_date}
- Duration: {duration}
- Target Difficulty: {difficulty}

SYLLABUS & REFERENCE CONTEXT:
{context}

EXACT OUTPUT FORMAT:

| Reg No: | | | | | | | | | | | | | | | | |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

| K.S. RANGASAMY COLLEGE OF TECHNOLOGY,<br>TIRUCHENGODE-637215<br>(An Autonomous Institution, Affiliated to Anna University, Chennai) | {dept} |
|---|---|

| {assessment} | | | |
|---|---|---|---|
| **Programme & Branch** | {programme} | **Semester** | {semester} |
| **Course Code & Name** | {course_code}&{course_name} | **Date** | {exam_date} |
| **Maximum Marks** | {max_marks} | **Duration** | {duration} |

{part_sections_template}

| Blooms Level | Marks |
|---|---|
| Remember (Re) | ... |
| Apply (Ap) | ... |
| Understand (Un) | ... |
| Total | {max_marks} |

| Q.No. | Course Outcomes | Mark |
|---|---|---|
(Generate rows strictly for each selected CO: Q.No list | CO: Description of outcome | Mark)

| Course Instructor | Course Coordinator | Module Coordinator | HoD / {dept} |
|---|---|---|---|
| | | | |
"""
        )
        
        formatted_prompt = prompt.format(
            programme=programme,
            semester=semester,
            course_code=course_code,
            course_name=course_name,
            max_marks=max_marks,
            assessment=assessment,
            exam_date=exam_date,
            duration=duration,
            difficulty=difficulty,
            co_list_str=co_list_str,
            dept=dept,
            context=context if context.strip() else f"Course syllabus for {course_name} covering {co_list_str}",
            part_structure_instructions=part_structure_instructions,
            part_sections_template=part_sections_template
        )
        
        response = self.llm.invoke(formatted_prompt)
        return response.content if hasattr(response, "content") else str(response)
