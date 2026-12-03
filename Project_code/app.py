from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import os, json, time, hashlib
import pymysql
from pymysql.cursors import DictCursor
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
app=Flask(__name__); app.secret_key=os.environ.get("ADAPTIVELEARN_SECRET","change-this-demo-secret")
DB_HOST=os.environ.get("DB_HOST", "127.0.0.1")
DB_PORT=int(os.environ.get("DB_PORT", "3306"))
DB_USER=os.environ.get("DB_USER", "root")
DB_PASSWORD=os.environ.get("DB_PASSWORD", "Omlet@18")
DB_NAME=os.environ.get("DB_NAME", "adaptivelearn")

class HybridRow(dict):
 def __getitem__(self, key):
  if isinstance(key, int):
   return list(self.values())[key]
  return super().__getitem__(key)

class CursorAdapter:
 def __init__(self, cursor): self.cursor=cursor
 def execute(self, sql, params=None):
  sql=sql.replace("INSERT OR IGNORE INTO", "INSERT IGNORE INTO").replace("?", "%s")
  self.cursor.execute(sql, params or ())
  return self
 def fetchone(self):
  row=self.cursor.fetchone()
  return HybridRow(row) if row is not None else None
 def fetchall(self):
  return [HybridRow(row) for row in self.cursor.fetchall()]
 def close(self): self.cursor.close()

class ConnectionAdapter:
 def __init__(self, conn): self.conn=conn
 def execute(self, sql, params=None):
  cur=CursorAdapter(self.conn.cursor())
  return cur.execute(sql, params)
 def commit(self): self.conn.commit()
 def close(self): self.conn.close()

def connect():
 return ConnectionAdapter(pymysql.connect(
  host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
  database=DB_NAME, charset="utf8mb4", cursorclass=DictCursor,
  autocommit=False, connect_timeout=10
 ))
def init_db():
 schema = [
 """CREATE TABLE IF NOT EXISTS users (
 id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(120) NOT NULL,
 email VARCHAR(255) NOT NULL UNIQUE, password VARCHAR(255) NOT NULL,
 role VARCHAR(20) NOT NULL DEFAULT 'student'
 ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
 """CREATE TABLE IF NOT EXISTS enrollments (
 user_id INT NOT NULL, course_id VARCHAR(80) NOT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(user_id, course_id),
 CONSTRAINT fk_enrollments_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
 ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
 """CREATE TABLE IF NOT EXISTS attempts (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, course_id VARCHAR(80) NOT NULL,
 correct INT NOT NULL, total INT NOT NULL, response_seconds DOUBLE, hints INT,
 confidence INT, answer VARCHAR(255), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_attempts_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 INDEX idx_attempts_user_course(user_id, course_id)
 ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
 """CREATE TABLE IF NOT EXISTS mistakes (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, course_id VARCHAR(80) NOT NULL,
 question TEXT, explanation TEXT, due_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 reviewed TINYINT(1) DEFAULT 0,
 CONSTRAINT fk_mistakes_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 INDEX idx_mistakes_user_reviewed(user_id, reviewed)
 ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"""
 ]
 c=connect()
 try:
  for statement in schema: c.execute(statement)
  c.commit()
 finally: c.close()
try:
 init_db()
except Exception as e:
 raise RuntimeError(
  f"Could not connect to MySQL database '{DB_NAME}' at {DB_HOST}:{DB_PORT}. "
  "Create the database and check DB_HOST, DB_USER, DB_PASSWORD, and DB_NAME in your environment. "
  f"Original error: {e}"
 ) from e
COURSES=[
("python-vars","Python Variables","Programming","Beginner","Store and update values using variables, naming rules, and basic types.","Variables give names to values. Example: age = 20; name = 'Asha'. Use descriptive names and remember that = assigns a value.","age = 20\nname = 'Asha'\nprint(name, age)","What does x = 5 do?","It assigns the value 5 to the variable x.","It compares x with 5.","It prints x.","It deletes x.","A"),
("python-types","Python Data Types","Programming","Beginner","Understand integers, floats, strings, and booleans.","Python infers common types: int (3), float (3.5), str ('hello'), bool (True/False). Use type(value) to inspect a value.","price = 19.99\nactive = True\nprint(type(price).__name__)","Which value is a string?","42","3.14","'hello'","False","C"),
("python-if","Conditional Statements","Programming","Beginner","Make decisions with if, elif, and else.","A conditional runs a block when its expression is true. Indentation defines the block.","score = 78\nif score >= 50:\n    print('Pass')\nelse:\n    print('Try again')","Which keyword handles the alternative branch when an if condition is false?","for","else","def","return","B"),
("python-loops","Loops","Programming","Beginner","Repeat work using for and while loops.","Use for to iterate over a sequence or range. Use while when repetition depends on a condition. Avoid infinite loops.","for i in range(3):\n    print(i)","How many times does range(3) iterate?","2","3","4","It never ends","B"),
("python-functions","Functions","Programming","Beginner","Organize reusable logic with parameters and return values.","Define a function with def. Parameters receive inputs; return sends a result back to the caller.","def double(n):\n    return n * 2\nprint(double(4))","What does return do in a function?","Repeats the function forever","Sends a value back to the caller","Displays a value only","Defines a variable","B"),
("python-lists","Lists","Programming","Beginner","Store ordered collections and access items by index.","Lists are ordered and mutable. Indexing starts at 0. append() adds an item to the end.","colors = ['red', 'blue']\ncolors.append('green')\nprint(colors[0])","What is the index of the first list item?","0","1","-1 only","It has no index","A"),
("sql-basics","SQL Fundamentals","Data","Beginner","Retrieve rows using SELECT, WHERE, and ORDER BY.","SELECT chooses columns, FROM names a table, WHERE filters rows. Example: SELECT name FROM students WHERE score >= 60;","SELECT name FROM students WHERE score >= 60;","Which SQL clause filters rows?","ORDER BY","WHERE","SELECT","GROUP BY","B"),
("html-css","HTML & CSS","Web Development","Beginner","Structure pages with HTML and style them with CSS.","HTML defines semantic structure; CSS controls presentation. A class selector begins with a dot, such as .card { padding: 1rem; }.","<h1>Hello, learner!</h1>\n<p>My first page.</p>","Which technology primarily styles an HTML page?","SQL","CSS","Flask","Python","B"),
("javascript","JavaScript Basics","Web Development","Beginner","Use variables, conditions, functions, and browser events.","JavaScript adds behavior to web pages. const declares a binding that cannot be reassigned; let supports reassignment.","const score = 8;\nconsole.log(score >= 5);","What does console.log() do?","Logs a value to the console","Creates a database table","Styles a page","Starts a Flask server","A"),
("data-analysis","Data Analysis Essentials","Data","Intermediate","Summarize data and interpret patterns responsibly.","Start by checking missing values, distributions, and units. A mean is sensitive to outliers; the median is more robust.","scores = [60, 70, 80]\nprint(sum(scores) / len(scores))","What is the mean of 60, 70, and 80?","65","70","75","80","B"),
("machine-learning","Machine Learning Basics","AI & Data Science","Intermediate","Learn features, labels, training, and evaluation.","A model learns patterns from training data. Evaluate on held-out data to estimate generalization; avoid leakage from test data.","features = ['accuracy', 'time', 'hints', 'confidence']\nprint(len(features))","Why keep a test set separate?","To make training slower","To estimate performance on unseen data","To increase the number of labels","To remove the need for evaluation","B"),
("mlp","Neural Networks & MLP","AI & Data Science","Intermediate","Understand input features, hidden layers, and mastery estimates.","An MLP passes numeric inputs through weighted layers and nonlinear activations. Its predictions are estimates, not direct proof of a learner's true knowledge.","inputs = [0.8, 35, 1, 4]\nprint('accuracy, response_time, hints, confidence:', inputs)","What is the role of hidden layers in an MLP?","Store course videos","Learn nonlinear relationships between inputs and outputs","Replace all training data","Guarantee perfect predictions","B"),
("git","Git & GitHub","Developer Tools","Beginner","Track changes and collaborate on code.","Git records project history as commits. A typical flow is git add, git commit, then push to a remote repository.","git status","Which command records staged changes in history?","git commit","git status","git clone","git pull","A"),
("react","React Fundamentals","Web Development","Intermediate","Build interfaces from reusable components.","React components describe UI. Props pass data into components, while state stores data that changes over time.","function Welcome({name}) { return <h1>Hello {name}</h1>; }","What are props commonly used for?","Passing data to a component","Installing Python packages","Querying SQL tables","Starting a virtual machine","A"),
("apis","REST APIs & JSON","Backend","Intermediate","Exchange structured data between clients and servers.","HTTP GET commonly retrieves data; POST commonly submits data. JSON represents structured values using objects, arrays, strings, numbers, booleans, and null.","{\"course\":\"Python\",\"level\":1}","Which format is shown in the example?","CSV","JSON","HTML","SQL","B"),
("cybersecurity","Cybersecurity Basics","Security","Beginner","Recognize safer authentication and common threats.","Use unique passwords and multi-factor authentication. Never store plaintext passwords; hash them with a suitable password-hashing algorithm.","print('Use unique passwords and MFA')","What is a safer way to store user passwords?","Plain text","Reversible encoding only","A salted password hash","A public spreadsheet","C"),
("cloud","Cloud Computing","Cloud & DevOps","Beginner","Understand scalable compute, storage, and managed services.","Cloud services provide resources over a network. Shared responsibility means providers and customers each secure parts of the system.","print('compute + storage + networking')","What is a common benefit of cloud infrastructure?","No security responsibilities","On-demand scalable resources","Guaranteed zero downtime","No need for backups","B"),
("linux","Linux Command Line","Developer Tools","Beginner","Navigate files and run commands in a shell.","pwd shows the current directory; ls lists files; cd changes directory. Check commands before running destructive operations.","pwd\nls","Which command shows the current directory?","pwd","rm","mkdir","touch","A"),
("testing","Software Testing","Software Engineering","Intermediate","Use tests to check expected behavior and catch regressions.","A unit test checks a small unit in isolation. Tests should cover normal cases, boundaries, and invalid inputs.","assert 2 + 2 == 4","What does a unit test usually verify?","An entire company strategy","A small unit of behavior","Only website colors","Internet speed","B"),
("ux","UI/UX Design Basics","Design","Beginner","Design clear interfaces around user needs and feedback.","Good UX makes tasks understandable and accessible. Use consistent hierarchy, readable contrast, and feedback for user actions.","print('Observe, prototype, test, iterate')","What should usability testing primarily reveal?","Whether users can complete tasks effectively","Only the developer's preferences","The model's training loss","Database file size","A")
]
# MySQL connection and schema initialization are defined above.
def login_required(f):
 @wraps(f)
 def w(*a,**kw):
  if "uid" not in session: return redirect(url_for("login"))
  return f(*a,**kw)
 return w
def course_obj(row):
 # Course tuples contain 13 fields: id, title, category, level, summary,
 # lesson, example, question, options A-D, and the correct option letter.
 # Keep explanation separate because it is not stored as a tuple field.
 return dict(id=row[0], title=row[1], category=row[2], level=row[3],
             summary=row[4], lesson=row[5], example=row[6], question=row[7],
             a=row[8], b=row[9], c=row[10], d=row[11], correct=row[12],
             explanation="Review the lesson and compare each answer with the concept: " + row[4])
def course_by_id(cid):
 for x in map(course_obj,COURSES):
  if x["id"]==cid:return x
 return None
def user_mastery(uid,cid=None):
 c=connect()
 sql="SELECT course_id, SUM(correct)*1.0/SUM(total) acc, AVG(response_seconds) secs, AVG(hints) hints, AVG(confidence) conf, COUNT(*) attempts FROM attempts WHERE user_id=?"
 args=[uid]
 if cid: sql+=" AND course_id=?"; args.append(cid)
 sql+=" GROUP BY course_id"
 rows=c.execute(sql,args).fetchall(); c.close()
 return {r["course_id"]:r for r in rows}
def estimate(r):
 if not r:return 35.0
 # Deterministic demo estimator aligned with the MLP feature contract; train script can replace with a fitted model.
 acc=float(r["acc"] or 0); secs=float(r["secs"] or 60); hints=float(r["hints"] or 0); conf=float(r["conf"] or 3)
 return round(max(0,min(100,100*(.62*acc+.18*max(0,1-min(secs,120)/120)+.10*max(0,1-hints/4)+.10*(conf-1)/4))),1)
@app.context_processor
def inject():
 return {"me":session.get("name"),"role":session.get("role"),"courses":[course_obj(x) for x in COURSES]}
@app.route("/")
def index():
 return redirect(url_for("dashboard")) if "uid" in session else redirect(url_for("login"))
@app.route("/register",methods=["GET","POST"])
def register():
 if request.method=="POST":
  name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower(); password=request.form.get("password",""); role=request.form.get("role","student")
  if not name or not email or len(password)<6: flash("Enter your name, email, and a password with at least 6 characters."); return redirect(url_for("register"))
  if role not in ("student","faculty"): role="student"
  try:
   c=connect(); c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",(name,email,generate_password_hash(password),role)); c.commit(); c.close(); flash("Account created. Please sign in."); return redirect(url_for("login"))
  except pymysql.err.IntegrityError: flash("That email is already registered.")
 return render_template("auth.html",mode="register")
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  email=request.form.get("email","").strip().lower(); password=request.form.get("password","")
  c=connect(); u=c.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone(); c.close()
  if u and check_password_hash(u["password"],password):
   session.update(uid=u["id"],name=u["name"],role=u["role"]); return redirect(url_for("faculty") if u["role"]=="faculty" else url_for("dashboard"))
  flash("Email or password is incorrect.")
 return render_template("auth.html",mode="login")
@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("login"))
@app.route("/dashboard")
@login_required
def dashboard():
 if session.get("role") == "faculty": return redirect(url_for("faculty"))
 records=user_mastery(session["uid"]); stats=[]
 for co in map(course_obj,COURSES):
  r=records.get(co["id"]); stats.append({**co,"mastery":estimate(r),"attempts":int(r["attempts"]) if r else 0,"acc":round(float(r["acc"])*100) if r else 0})
 avg=round(sum(x["mastery"] for x in stats if x["attempts"])/max(1,sum(1 for x in stats if x["attempts"])))
 return render_template("dashboard.html",stats=stats,overall=avg,active=sum(1 for x in stats if x["attempts"]),mistakes=mistake_count())
def mistake_count():
 c=connect(); n=c.execute("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND reviewed=0",(session["uid"],)).fetchone()[0]; c.close(); return n
@app.route("/catalog")
@login_required
def catalog():
 if session.get("role") != "student": return redirect(url_for("faculty"))
 q=request.args.get("q","").lower(); cat=request.args.get("category","")
 c=connect(); enrolled={r["course_id"] for r in c.execute("SELECT course_id FROM enrollments WHERE user_id=?",(session["uid"],)).fetchall()}; c.close()
 data=[x for x in map(course_obj,COURSES) if (q in (x["title"]+" "+x["summary"]+" "+x["category"]).lower()) and (not cat or x["category"]==cat)]
 return render_template("catalog.html",items=data,enrolled=enrolled,categories=sorted(set(x[2] for x in COURSES)))
@app.route("/enroll/<cid>",methods=["POST"])
@login_required
def enroll(cid):
 if session.get("role") != "student": return redirect(url_for("faculty"))
 if not course_by_id(cid): flash("Course not found."); return redirect(url_for("catalog"))
 c=connect(); c.execute("INSERT OR IGNORE INTO enrollments(user_id,course_id) VALUES(?,?)",(session["uid"],cid)); c.commit(); c.close(); flash("Course added to Your Curriculum."); return redirect(url_for("curriculum"))
@app.route("/curriculum")
@login_required
def curriculum():
 if session.get("role") != "student": return redirect(url_for("faculty"))
 c=connect(); ids=[r["course_id"] for r in c.execute("SELECT course_id FROM enrollments WHERE user_id=? ORDER BY created_at DESC",(session["uid"],)).fetchall()]; c.close()
 return render_template("curriculum.html",items=[course_by_id(i) for i in ids if course_by_id(i)])
@app.route("/course/<cid>")
@login_required
def course(cid):
 if session.get("role") != "student": return redirect(url_for("faculty"))
 co=course_by_id(cid)
 if not co:return "Course not found",404
 c=connect(); enrolled=c.execute("SELECT 1 FROM enrollments WHERE user_id=? AND course_id=?",(session["uid"],cid)).fetchone(); c.close()
 if not enrolled:return redirect(url_for("enroll",cid=cid)) if False else redirect(url_for("catalog"))
 r=user_mastery(session["uid"],cid).get(cid)
 return render_template("roadmap.html",co=co,mastery=estimate(r),attempts=int(r["attempts"]) if r else 0)
@app.route("/quiz/<cid>",methods=["GET","POST"])
@login_required
def quiz(cid):
 if session.get("role") != "student": return redirect(url_for("faculty"))
 co=course_by_id(cid)
 if not co:return "Course not found",404
 if request.method=="POST":
  answer=request.form.get("answer",""); hints=int(request.form.get("hints",0)); conf=max(1,min(5,int(request.form.get("confidence",3)))); secs=max(1,float(request.form.get("seconds",30)))
  correct=answer==co["correct"]
  c=connect(); c.execute("INSERT INTO attempts(user_id,course_id,correct,total,response_seconds,hints,confidence,answer) VALUES(?,?,?,?,?,?,?,?)",(session["uid"],cid,int(correct),1,secs,hints,conf,answer))
  if not correct:c.execute("INSERT INTO mistakes(user_id,course_id,question,explanation) VALUES(?,?,?,?)",(session["uid"],cid,co["question"],co["explanation"]))
  c.commit(); c.close()
  return render_template("feedback.html",co=co,correct=correct,answer=answer,hints=hints,confidence=conf,secs=secs)
 return render_template("quiz.html",co=co)
@app.route("/mistakes")
@login_required
def mistakes():
 if session.get("role") != "student": return redirect(url_for("faculty"))
 c=connect(); rows=c.execute("SELECT * FROM mistakes WHERE user_id=? ORDER BY reviewed ASC,due_at",(session["uid"],)).fetchall(); c.close()
 return render_template("mistakes.html",rows=rows)
@app.route("/mistake/<int:mid>/review",methods=["POST"])
@login_required
def review_mistake(mid):
 if session.get("role") != "student": return redirect(url_for("faculty"))
 c=connect(); c.execute("UPDATE mistakes SET reviewed=1 WHERE id=? AND user_id=?",(mid,session["uid"])); c.commit(); c.close(); return redirect(url_for("mistakes"))
@app.route("/faculty")
@login_required
def faculty():
 if session.get("role")!="faculty":return redirect(url_for("dashboard"))
 c=connect(); students=c.execute("SELECT id,name,email FROM users WHERE role='student' ORDER BY name").fetchall()
 results=[]
 for s in students:
  rows=c.execute("SELECT course_id,SUM(correct)*1.0/SUM(total) acc,COUNT(*) attempts FROM attempts WHERE user_id=? GROUP BY course_id",(s["id"],)).fetchall()
  vals=[float(r["acc"] or 0) for r in rows]; results.append({"id":s["id"],"name":s["name"],"email":s["email"],"attempts":sum(int(r["attempts"]) for r in rows),"mastery":round(sum(vals)/len(vals)*100) if vals else 0,"weak":", ".join(course_by_id(r["course_id"])["title"] for r in rows if float(r["acc"] or 0)<.6) or "No flagged topics"})
  results[-1]["attempts"]=int(results[-1]["attempts"])
 c.close(); return render_template("faculty.html",students=results)
if __name__=="__main__": app.run(debug=True)
