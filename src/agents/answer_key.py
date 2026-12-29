from langchain_core.prompts import PromptTemplate
from src.llm_helper import get_resilient_llm

class AnswerKeyAgent:
    def __init__(self):
        self.llm = get_resilient_llm(temperature=0.2)
        
    def generate_answers(self, validated_questions: str, context: str, exam_details: dict, set_label: str = ""):
        """
        Generates rich, comprehensive, faculty-grade model answers and granular point-wise
        evaluation rubrics for every generated question (covering both options for all internal choices).
        Supports Set A / Set B variations.
        """
        course_name = exam_details.get("course_name", "")
        course_code = exam_details.get("course_code", "")
        base_assessment = exam_details.get("assessment_type", "Continuous Assessment Test - I")
        assessment = f"{base_assessment} ({set_label})" if set_label else base_assessment

        prompt = PromptTemplate(
            input_variables=["questions", "context", "course_name", "course_code", "assessment"],
            template="""You are the Chief Academic Evaluator and Head of Examination Assessment for University Autonomous Engineering Examinations.

Generate an EXHAUSTIVE, HIGH-CONTENT, POINT-WISE **OFFICIAL ANSWER KEY & EVALUATION RUBRIC** for the provided examination question paper.

EXAM DETAILS:
- Course: {course_code} - {course_name}
- Assessment: {assessment}

QUESTION PAPER:
{questions}

SYLLABUS & REFERENCE CONTEXT:
{context}

CRITICAL INSTRUCTIONS FOR EXPANDED, HIGH-CONTENT MODEL ANSWERS:

1. **COMPREHENSIVE COVERAGE**:
   - Provide complete, in-depth, rigorous answers for EVERY question.
   - For PART A (2-Mark Questions):
     * Detailed definition / principle statement (1 Mark)
     * Key characteristics / classification / real-world example / formula / diagram (1 Mark)
   - For PART B & PART C (Optional OR Choices):
     * You MUST provide full, expansive answers for **BOTH OPTIONS** in all internal choice pairs (`a.` AND `b.` for every question number: 11a & 11b, 12a & 12b, 13a & 13b, 14a & 14b, etc.).

2. **GRANULAR POINT-WISE MARK ALLOCATION**:
   - Every single concept, paragraph, or bullet point MUST have its explicit mark allocation clearly noted in brackets at the end (e.g. `(2 Marks)`, `(3 Marks)`, `(4 Marks)`, `(5 Marks)`).
   - The sum of marks for all points in a question MUST exactly equal the total marks of that question (e.g. 2 Marks for Part A, 10 or 16 Marks for Part B, 8 or 16 Marks for Part C).

3. **RICH STRUCTURAL CONTENT REQUIREMENTS**:
   - **Bullet Points with Bold Headings**: Break down each answer into structured, bolded sub-sections (e.g. `* **On-demand self-service:** ... (2 Marks)`).
   - **Architectures & Diagrams**: Include descriptive ASCII / flow diagrams or step-by-step component walkthroughs (`* **Architecture / Flow:** Client -> API Gateway -> Service Layer -> Database (3 Marks)`).
   - **Comparison & Contrast Tables**: Whenever a question asks to compare/differentiate, provide a multi-parameter comparison table or parameter-wise points with marks for each comparison metric.
   - **Formulas & Equations**: Explicitly state mathematical formulas, ROI metrics, derivations, or algorithmic pseudo-code with mark divisions.
   - **Real-World Examples**: Include practical industrial/engineering applications and examples (e.g. AWS, GCP, PyTorch, Kubernetes, Transformer models, etc.).

4. **EXACT FORMAT EXAMPLE**:

### PART A (10 x 2 = 20 Marks)

**1. Define Cloud Computing.**
* **Definition:** A model enabling ubiquitous, convenient, on-demand network access to a shared pool of configurable computing resources (networks, servers, storage, applications) that can be rapidly provisioned with minimal management effort. (1 Mark)
* **Essential NIST Characteristics:** On-demand self-service, broad network access, resource pooling, rapid elasticity, and measured service. (1 Mark)

### PART B (4 x 10 = 40 Marks)

**11. a. Explain the five main characteristics of Cloud Computing with examples.**
* **On-demand self-service:** Consumers can unilaterally provision computing capabilities such as server time and network storage automatically without requiring human interaction with each service provider (e.g., launching an EC2 instance via AWS Management Console). (2 Marks)
* **Broad network access:** Capabilities are available over the network and accessed through standard mechanisms that promote use by heterogeneous thin or thick client platforms (e.g., mobile phones, tablets, laptops, and workstations). (2 Marks)
* **Resource pooling:** The provider's computing resources are pooled to serve multiple consumers using a multi-tenant model, with different physical and virtual resources dynamically assigned and reassigned according to consumer demand (e.g., multi-tenant cloud storage clusters). (2 Marks)
* **Rapid elasticity:** Capabilities can be elastically provisioned and released, in some cases automatically, to scale rapidly outward and inward commensurate with demand (e.g., auto-scaling web servers during Black Friday sales). (2 Marks)
* **Measured service:** Cloud systems automatically control and optimize resource use by leveraging a metering capability at some level of abstraction appropriate to the type of service (e.g., pay-per-second compute or pay-per-GB storage billing). (2 Marks)

**11. b. Compare and contrast Cluster Computing and Grid Computing.**
* **Location & Geodistribution:** Cluster nodes are typically located in a single physical room/data center connected via high-speed LAN, whereas Grid nodes are geographically distributed across disparate locations connected via WAN/Internet. (2 Marks)
* **Node Homogeneity:** Clusters generally consist of homogeneous dedicated hardware and uniform OS configurations, while Grids inherently integrate heterogeneous, non-dedicated systems with diverse operating platforms. (2 Marks)
* **Resource Management & Administration:** Clusters have a centralized single administrative domain with a dedicated resource scheduler (e.g., Slurm), whereas Grids feature decentralized administrative domains with multi-tier federated brokers. (2 Marks)
* **Network & Interconnect:** Clusters utilize dedicated low-latency, high-bandwidth interconnects (e.g., InfiniBand), whereas Grids rely on shared public or wide-area internet connections with variable latencies. (2 Marks)
* **Primary Objective & Workload Type:** Clusters are optimized for High-Performance Computing (HPC) parallel tightly-coupled jobs, while Grids are tailored for distributed high-throughput computing and collaborative resource sharing. (2 Marks)

Output the complete, rich Answer Key in clean markdown with full point-wise mark allocation.
"""
        )
        
        formatted_prompt = prompt.format(
            questions=validated_questions,
            context=context if context.strip() else f"Standard academic curriculum for {course_name}",
            course_name=course_name,
            course_code=course_code,
            assessment=assessment
        )
        
        response = self.llm.invoke(formatted_prompt)
        return response.content if hasattr(response, "content") else str(response)

