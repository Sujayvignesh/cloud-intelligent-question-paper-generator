import os
import pypdf
import docx

class DocumentProcessor:
    def __init__(self):
        self.co_extracted_text = {}  # e.g., {'CO1': '...', 'CO2': '...', 'General': '...'}

    def reset(self):
        """Clears existing loaded document text."""
        self.co_extracted_text = {}

    def extract_file_content(self, file_path: str) -> str:
        """Extracts plain text from PDF, DOCX, or TXT."""
        if not file_path or not os.path.exists(file_path):
            return ""
            
        ext = os.path.splitext(file_path)[1].lower()
        content = ""
        
        try:
            if ext == '.pdf':
                reader = pypdf.PdfReader(file_path)
                text_list = []
                for page in reader.pages:
                    t = page.extract_text()
                    if t:
                        text_list.append(t)
                content = "\n".join(text_list)
                
            elif ext == '.docx':
                doc = docx.Document(file_path)
                content = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
                
            elif ext in ['.txt', '.md', '.csv']:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
        except Exception as e:
            print(f"Error parsing document {file_path}: {e}")
            
        return content.strip()

    def add_direct_text(self, text: str, co_tag: str = "General") -> int:
        """Adds raw text content under a specific Course Outcome tag."""
        if text and text.strip():
            if co_tag not in self.co_extracted_text:
                self.co_extracted_text[co_tag] = []
            self.co_extracted_text[co_tag].append(text.strip())
            return len(text)
        return 0

    def process_document(self, file_path: str, co_tag: str = "General") -> int:
        """Loads and tags content for a specific CO or General."""
        content = self.extract_file_content(file_path)
        if content:
            if co_tag not in self.co_extracted_text:
                self.co_extracted_text[co_tag] = []
            self.co_extracted_text[co_tag].append(content)
            return len(content)
        return 0

    def retrieve_context(self, query: str = "") -> str:
        """Returns structured context partitioned by Course Outcomes."""
        if not self.co_extracted_text:
            return ""
        
        sections = []
        for tag, contents in self.co_extracted_text.items():
            combined = "\n\n".join(contents)
            if len(combined) > 25000:
                combined = combined[:25000] + "\n[...]"
            sections.append(f"=== {tag} SYLLABUS & REFERENCE MATERIALS ===\n{combined}")
            
        return "\n\n".join(sections)

    def get_all_context(self) -> str:
        """Alias for retrieve_context to return all loaded reference materials."""
        return self.retrieve_context()

    def extract_text_from_file(self, file_path: str) -> str:
        """Alias for extract_file_content."""
        return self.extract_file_content(file_path)

