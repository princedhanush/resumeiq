import os

# Ollama Configuration
OLLAMA_MODEL = "gpt-oss:120b-cloud"
OLLAMA_TIMEOUT = 120  # Seconds

# File Processing
SUPPORTED_EXTENSIONS = [".pdf", ".docx"]
MAX_TEXT_LENGTH = 6000  # Limit resume text to stay within LLM context window

# Industry Categories
INDUSTRY_DOMAINS = [
    "IT & Software",
    "Digital Marketing",
    "Design & Creative",
    "Finance",
    "Healthcare",
    "HR",
    "Sales",
    "Other"
]

# Experience Level Thresholds (Years)
EXPERIENCE_LEVELS = {
    "Fresher": (0, 1),
    "Junior": (1, 3),
    "Mid-Level": (3, 6),
    "Senior": (6, 100)
}

# Output Configuration
OUTPUT_FOLDER = "outputs"
EXCEL_FILENAME = "categorized_resumes.xlsx"

# Ensure output directory exists
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
