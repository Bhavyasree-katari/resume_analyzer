import os, sqlite3, tempfile
from flask import Flask, request, render_template_string, session, redirect
from werkzeug.security import generate_password_hash, check_password_hash
from extract import extract_text
from skills import find_skills
from score import match_score
from db import run

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(24)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB

HEAD = """
<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Resume-Job Match Analyzer</title>
<style>
  body { font-family: "Segoe UI", Arial, sans-serif; background: #f5f7fa;
         color: #1f2937; margin: 0; }
  header { background: #111827; color: white; padding: 24px; text-align: center; }
  header a { color: #93c5fd; margin: 0 8px; }
  main { max-width: 680px; margin: 32px auto; padding: 0 16px; }
  .card { background: white; border: 1px solid #e5e7eb; border-radius: 10px;
          padding: 24px; margin-bottom: 20px; }
  label { display: block; font-weight: 600; margin-bottom: 8px; }
  input, textarea { width: 100%; box-sizing: border-box; margin-bottom: 20px;
          padding: 10px; border: 1px solid #d1d5db; border-radius: 6px; font: inherit; }
  button { width: 100%; background: #2563eb; color: white; border: 0;
          padding: 12px; border-radius: 6px; font-size: 16px; cursor: pointer; }
  .score { font-size: 40px; font-weight: 700; color: #2563eb; }
  progress { width: 100%; height: 12px; }
  .tag { display: inline-block; padding: 4px 12px; margin: 4px; border-radius: 20px; }
  .ok { background: #dcfce7; color: #166534; }
  .no { background: #fee2e2; color: #991b1b; }
</style>
"""

AUTH = HEAD + """
<header><h1>{{ title }}</h1></header>
<main>
  <form class="card" method="post">
    {% if error %}<p class="tag no">{{ error }}</p>{% endif %}
    <label>Email</label>
    <input type="email" name="username" required>
    <label>Password</label>
    <input type="password" name="password" minlength="6" required>
    {% if title == "Create Account" %}
      <label>Confirm Password</label>
      <input type="password" name="confirm" minlength="6" required>
    {% endif %}
    <button>{{ title }}</button>
    <p>{% if title == "Login" %}<a href="/register">Create an account</a>
       {% else %}<a href="/login">Already have an account? Login</a>{% endif %}</p>
  </form>
</main>
"""

PAGE = HEAD + """
<header>
  <h1>Resume-Job Match Analyzer</h1>
  <a href="/history">View History</a> <a href="/logout">Logout</a>
</header>
<main>
  <form class="card" method="post" enctype="multipart/form-data">
    <label>Resume (PDF or DOCX)</label>
    <input type="file" name="resume" accept=".pdf,.docx" required
      onchange="if (this.files[0] && this.files[0].size > 2 * 1024 * 1024) { alert('Please upload a file smaller than 2 MB.'); this.value = ''; }">
    <p><small>Maximum file size: 2 MB</small></p>
    <label>Job Description</label>
    <textarea name="jd" rows="8" required></textarea>
    <button>Analyze Resume</button>
  </form>
  {% if error %}<div class="card">{{ error }}</div>{% endif %}
  {% if score is not none %}
  <div class="card">
    <label>Match Score</label>
    <div class="score">{{ score }}%</div>
    <progress value="{{ score }}" max="100"></progress>
    <h3>Matched Skills</h3>
    {% for s in matched %}<span class="tag ok">{{ s }}</span>{% endfor %}
    <h3>Missing Skills</h3>
    {% for s in missing %}<span class="tag no">{{ s }}</span>{% endfor %}
    <h3>Suggestions</h3>
    <ul>{% for s in missing %}
      <li>{{ s }}: add it to your resume if you know it; otherwise, consider learning it</li>
    {% endfor %}</ul>
    <h3>Resume Checklist</h3>
    {% for name, found in sections.items() %}
      <span class="tag {{ 'ok' if found else 'no' }}">
        {{ name|title }}: {{ 'Found' if found else 'Not found' }}</span>
    {% endfor %}
    <p><small>This score is an estimate, not an official ATS result.</small></p>
  </div>
  {% endif %}
</main>
"""

HISTORY = HEAD + """
<header><h1>Recent Checks</h1><a href="/">Back to Analyzer</a></header>
<main>
  {% for created, sc, miss in rows %}
    <div class="card"><b>{{ sc }}%</b> | {{ created }}<br>Missing: {{ miss or "None" }}</div>
  {% else %}
    <div class="card">No checks yet.</div>
  {% endfor %}
</main>
"""

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        if request.form["password"] != request.form["confirm"]:
            error = "Passwords do not match"
        else:
            try:
                run("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (request.form["username"].strip().lower(),
                     generate_password_hash(request.form["password"])))
                return redirect("/login")
            except sqlite3.IntegrityError:
                error = "Email already registered"
    return render_template_string(AUTH, title="Create Account", error=error)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        rows = run("SELECT id, password_hash FROM users WHERE username = ?",
                   (request.form["username"].strip().lower(),))
        if rows and check_password_hash(rows[0][1], request.form["password"]):
            session["user_id"] = rows[0][0]
            return redirect("/")
        error = "Invalid email or password"
    return render_template_string(AUTH, title="Login", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/", methods=["GET", "POST"])
def home():
    if "user_id" not in session:
        return redirect("/login")
    data = {"score": None, "error": None}
    if request.method == "POST":
        file = request.files["resume"]
        jd = request.form["jd"]
        ext = os.path.splitext(file.filename)[1].lower()
        try:
            with tempfile.TemporaryDirectory() as folder:
                path = os.path.join(folder, "resume" + ext)
                file.save(path)
                resume = extract_text(path)
            if not resume.strip():
                raise ValueError("No text found. Please upload a text-based PDF or DOCX.")
            have, need = find_skills(resume), find_skills(jd)
            score = match_score(resume, jd)
            missing = sorted(need - have)
            names = ["education", "skills", "projects",
                     "certifications", "github", "linkedin"]
            data.update(score=score, matched=sorted(have & need), missing=missing,
                        sections={n: n in resume.lower() for n in names})
            run("INSERT INTO checks (user_id, score, missing) VALUES (?, ?, ?)",
                (session["user_id"], score, ", ".join(missing)))
        except ValueError as e:
            data["error"] = str(e)
        except Exception:
            data["error"] = "Could not read this file. Please upload a valid PDF or DOCX."
    return render_template_string(PAGE, **data)

@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect("/login")
    rows = run("SELECT created, score, missing FROM checks "
               "WHERE user_id = ? ORDER BY id DESC LIMIT 10", (session["user_id"],))
    return render_template_string(HISTORY, rows=rows)

if __name__ == "__main__":
    app.run(debug=True)