import re
from extract import extract_text

SKILLS = [
    "python", "java", "c++", "javascript", "html", "css",
    "sql", "sqlite", "mysql", "flask", "django", "fastapi",
    "react", "git", "rest api", "machine learning", "nlp",
    "data structures", "algorithms", "oop",
]

def find_skills(text):
    text = " ".join(text.lower().split())
    found = set()
    for skill in SKILLS:
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9+#])"
        if re.search(pattern, text):
            found.add(skill)
    return found

if __name__ == "__main__":
    resume_skills = find_skills(extract_text("resume.pdf"))
    jd_skills = find_skills(open("jd.txt", encoding="utf-8").read())

    print("Matched:", sorted(resume_skills & jd_skills))
    print("Missing:", sorted(jd_skills - resume_skills))