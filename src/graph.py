from typing import Dict, Any, Optional, Callable
from src.agents.generator import QuestionGeneratorAgent
from src.agents.answer_key import AnswerKeyAgent
from src.agents.swapper import QuestionSwapperAgent
from src.agents.evaluator import StudentEvaluatorAgent

class WorkflowManager:
    def __init__(self):
        self.generator = QuestionGeneratorAgent()
        self.answer_key_agent = AnswerKeyAgent()
        self.swapper = QuestionSwapperAgent()
        self.evaluator = StudentEvaluatorAgent()

    def run(self, inputs: Dict[str, Any], progress_callback: Optional[Callable[[float, str], None]] = None) -> Dict[str, Any]:
        """
        Streamlined single-set execution pipeline:
        1. Generates the university question paper strictly based on selected COs
        2. Generates the full-text model answer key & grading rubrics
        """
        exam_details = inputs.get("exam_details", {})
        difficulty = inputs.get("difficulty", "Medium")
        context = inputs.get("context", "")
        reference_format = inputs.get("reference_format", "")
        selected_cos = inputs.get("selected_cos", ["CO1", "CO2", "CO3"])
        parts_config = inputs.get("parts_config", None)
        set_label = inputs.get("set_label", "")

        if progress_callback:
            progress_callback(0.3, "AI generating Question Paper based on selected Course Outcomes and configured Parts...")

        validated_questions = self.generator.generate_questions(
            exam_details=exam_details,
            topics=context[:2500] if context else f"Curriculum for {exam_details.get('course_name', 'Course')}",
            plan=reference_format or "Standard University OBE Format",
            context=context,
            difficulty=difficulty,
            selected_cos=selected_cos,
            parts_config=parts_config,
            set_label=set_label
        )

        if progress_callback:
            progress_callback(0.7, "AI generating Full Model Answer Key & Point-wise Rubrics...")

        answer_key = self.answer_key_agent.generate_answers(
            validated_questions=validated_questions,
            context=context,
            exam_details=exam_details,
            set_label=set_label
        )

        if progress_callback:
            progress_callback(0.9, "Finalizing documents...")

        return {
            "validated_questions": validated_questions,
            "answer_key": answer_key
        }

    def run_multi_set(self, inputs: Dict[str, Any], progress_callback: Optional[Callable[[float, str], None]] = None) -> Dict[str, Any]:
        """
        Generates both SET - A and SET - B with identical blueprint & CO coverage but distinct questions.
        """
        if progress_callback:
            progress_callback(0.15, "Generating SET - A Question Paper...")
        
        inputs_a = dict(inputs)
        inputs_a["set_label"] = "SET - A"
        res_a = self.run(inputs_a, progress_callback=lambda p, d: progress_callback(p * 0.45, f"[SET A] {d}") if progress_callback else None)

        if progress_callback:
            progress_callback(0.55, "Generating SET - B Question Paper (distinct questions)...")

        inputs_b = dict(inputs)
        inputs_b["set_label"] = "SET - B"
        res_b = self.run(inputs_b, progress_callback=lambda p, d: progress_callback(0.5 + p * 0.45, f"[SET B] {d}") if progress_callback else None)

        return {
            "set_a_paper": res_a["validated_questions"],
            "set_a_answers": res_a["answer_key"],
            "set_b_paper": res_b["validated_questions"],
            "set_b_answers": res_b["answer_key"]
        }

    def suggest_alternatives(self, course_name: str, course_code: str, target_qno: str, current_question_text: str, blooms_level: str, co: str, po: str, marks: int, context_notes: str = "") -> str:
        return self.swapper.suggest_alternatives(course_name, course_code, target_qno, current_question_text, blooms_level, co, po, marks, context_notes)

    def evaluate_student(self, student_name: str, roll_no: str, question_paper_text: str, model_answer_key_text: str, student_submission_text: str) -> str:
        return self.evaluator.evaluate_answers(student_name, roll_no, question_paper_text, model_answer_key_text, student_submission_text)

