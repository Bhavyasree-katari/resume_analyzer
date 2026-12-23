from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from extract import extract_text
from skills import find_skills

def match_score(resume, jd):
    vectors = TfidfVectorizer(stop_words="english").fit_transform([resume, jd])
    text_score = cosine_similarity(vectors[0], vectors[1])[0][0]

    jd_skills = find_skills(jd)
    if not jd_skills:
        return round(float(text_score) * 100)

    skill_score = len(jd_skills & find_skills(resume)) / len(jd_skills)
    return round(float(0.7 * skill_score + 0.3 * text_score) * 100)

if __name__ == "__main__":
    resume = extract_text("resume.pdf")
    jd = open("jd.txt", encoding="utf-8").read()
    print("Match score:", match_score(resume, jd), "%")