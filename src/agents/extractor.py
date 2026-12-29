from langchain_core.prompts import PromptTemplate
from src.llm_helper import get_resilient_llm

class TopicExtractorAgent:
    def __init__(self):
        self.llm = get_resilient_llm(temperature=0.3)
        
    def extract_topics(self, course_name: str, course_code: str, context: str):
        """
        Extracts key topics and syllabus modules from the retrieved document context or course title.
        """
        prompt = PromptTemplate(
            input_variables=["course_name", "course_code", "context"],
            template="""You are an expert Academic Curriculum and Syllabus Analyst.

Course: {course_code} - {course_name}

Context / Uploaded Study Material:
{context}

Task:
1. Extract and organize the key topics, sub-topics, definitions, principles, processes, and problem domains relevant for examination.
2. Group them into 3 logical Course Outcome Units:
   - Unit 1 / CO1: Fundamental concepts, definitions, introductory principles.
   - Unit 2 / CO2: Methodologies, architectures, processes, classifications, and comparisons.
   - Unit 3 / CO3: Advanced techniques, applications, analysis, and problem-solving scenarios.

If the context text is brief or empty, formulate standard university curriculum topics for {course_code} - {course_name}.

Output a structured, crisp list of topics with clear CO alignment. Do not include conversational filler.
"""
        )
        
        formatted_prompt = prompt.format(
            course_name=course_name,
            course_code=course_code,
            context=context if context.strip() else f"Standard academic curriculum for {course_name}"
        )
        
        response = self.llm.invoke(formatted_prompt)
        return response.content if hasattr(response, "content") else str(response)
