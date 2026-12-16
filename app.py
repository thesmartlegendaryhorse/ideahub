from flask import Flask, render_template, session, redirect, url_for, abort, request, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "dev-only-change_me"  # temporary; later it moves to a .env file

DB_PATH = os.path.join(app.instance_path, "ideahub.sqlite3")


def get_db():
    os.makedirs(app.instance_path, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'member',
            full_name TEXT NOT NULL DEFAULT '',
            bio TEXT NOT NULL DEFAULT '',
            avatar_url TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS ideas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            author_id INTEGER NOT NULL,
            votes INTEGER NOT NULL DEFAULT 0,
            is_featured INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'pending',
            published_at TEXT,
            rejection_reason TEXT,
            FOREIGN KEY (author_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idea_id INTEGER NOT NULL,
            author_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (idea_id) REFERENCES ideas(id) ON DELETE CASCADE,
            FOREIGN KEY (author_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS votes (
            user_id INTEGER NOT NULL,
            idea_id INTEGER NOT NULL,
            PRIMARY KEY (user_id, idea_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (idea_id) REFERENCES ideas(id) ON DELETE CASCADE
        );
    """)

    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        members = [
            ("ahmed@example.com", "ahmed", generate_password_hash("password"), "member", "Ahmed Example", "Club member who likes hackathons.", ""),
            ("sara@example.com", "sara", generate_password_hash("password"), "member", "Sara Example", "Club member interested in learning.", ""),
            ("admin@example.com", "admin", generate_password_hash("password"), "admin", "IdeaHub Admin", "Reviews and moderates proposals.", ""),
        ]
        db.executemany("INSERT INTO users (email, username, password, role, full_name, bio, avatar_url) VALUES (?, ?, ?, ?, ?, ?, ?)", members)

    if db.execute("SELECT COUNT(*) FROM ideas").fetchone()[0] == 0:
        ahmed = db.execute("SELECT id FROM users WHERE username='ahmed'").fetchone()[0]
        sara = db.execute("SELECT id FROM users WHERE username='sara'").fetchone()[0]
        db.executemany("""
            INSERT INTO ideas (title, description, category, author_id, votes, is_featured, status, published_at, rejection_reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            ("Monthly Hackathon", "A short hackathon every month where members build small projects in teams.", "Event", ahmed, 8, 1, "approved", "2026-12-01", None),
            ("Study Groups", "Weekly study groups per module, led by volunteers.", "Improvement", sara, 42, 0, "approved", "2026-12-03", None),
            ("Linux Workshop", "A beginner workshop on installing and using Linux.", "Event", sara, 0, 0, "pending", None, None),
            ("Tech Podcast", "A podcast about tech in the club.", "Project", ahmed, 0, 0, "rejected", None, "Too vague: explain the format and who hosts it."),
        ])

    if db.execute("SELECT COUNT(*) FROM comments").fetchone()[0] == 0:
        idea_id = db.execute("SELECT id FROM ideas WHERE title='Monthly Hackathon'").fetchone()[0]
        sara = db.execute("SELECT id FROM users WHERE username='sara'").fetchone()[0]
        ahmed = db.execute("SELECT id FROM users WHERE username='ahmed'").fetchone()[0]
        db.executemany("INSERT INTO comments (idea_id, author_id, content, created_at) VALUES (?, ?, ?, ?)", [
            (idea_id, sara, "Great idea!", "2026-12-02"),
            (idea_id, ahmed, "Thank you!", "2026-12-02"),
        ])

    db.commit()
    db.close()


init_db()


def public_ideas(db, search="", category="", sort="popular"):
    conditions = ["i.status = 'approved'"]
    params = []
    if search:
        conditions.append("(LOWER(i.title) LIKE ? OR LOWER(i.description) LIKE ?)")
        params.extend([f"%{search.lower()}%", f"%{search.lower()}%"])
    if category:
        conditions.append("i.category = ?")
        params.append(category)
    order = "i.is_featured DESC, i.votes DESC" if sort != "recent" else "i.published_at DESC"
    return db.execute("""
        SELECT i.*, u.username AS author,
               (SELECT COUNT(*) FROM comments c WHERE c.idea_id=i.id) AS comments
        FROM ideas i JOIN users u ON u.id=i.author_id
        WHERE """ + " AND ".join(conditions) + " ORDER BY " + order, params).fetchall()


# ---------- PUBLIC PAGES ----------
@app.route("/")
def feed():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    sort = request.args.get("sort", "popular")
    db = get_db()
    ideas = public_ideas(db, query, category, sort)
    db.close()
    return render_template("feed.html", ideas=ideas, q=query,
                           category=category, sort=sort)


@app.route("/idea/<int:idea_id>", methods=["GET", "POST"])
def idea_detail(idea_id):
    db = get_db()
    idea = db.execute("""
        SELECT i.*, u.username AS author,
               (SELECT COUNT(*) FROM comments c WHERE c.idea_id=i.id) AS comments
        FROM ideas i JOIN users u ON u.id=i.author_id
        WHERE i.id=? AND i.status='approved'
    """, (idea_id,)).fetchone()
    if idea is None:
        db.close()
        abort(404)

    if request.method == "POST":
        if not session.get("role"):
            db.close()
            return redirect(url_for("login"))
        action = request.form.get("action")
        user = db.execute("SELECT id, username FROM users WHERE username=?", (session["username"],)).fetchone()
        if action == "vote":
            if not db.execute("SELECT 1 FROM votes WHERE user_id=? AND idea_id=?", (user["id"], idea_id)).fetchone():
                db.execute("INSERT INTO votes (user_id, idea_id) VALUES (?, ?)", (user["id"], idea_id))
                db.execute("UPDATE ideas SET votes=votes+1 WHERE id=?", (idea_id,))
                flash("Vote added.", "ok")
        elif action == "withdraw_vote":
            if db.execute("SELECT 1 FROM votes WHERE user_id=? AND idea_id=?", (user["id"], idea_id)).fetchone():
                db.execute("DELETE FROM votes WHERE user_id=? AND idea_id=?", (user["id"], idea_id))
                db.execute("UPDATE ideas SET votes=MAX(0, votes-1) WHERE id=?", (idea_id,))
                flash("Vote withdrawn.", "ok")
        elif action == "comment":
            content = request.form.get("content", "").strip()
            if not content:
                flash("Comment cannot be empty.", "error")
            else:
                db.execute("INSERT INTO comments (idea_id, author_id, content, created_at) VALUES (?, ?, ?, ?)",
                           (idea_id, user["id"], content, date.today().isoformat()))
                flash("Comment posted.", "ok")
        db.commit()
        db.close()
        return redirect(url_for("idea_detail", idea_id=idea_id))

    comments = db.execute("""
        SELECT c.*, u.username AS author
        FROM comments c JOIN users u ON u.id=c.author_id
        WHERE c.idea_id=? ORDER BY c.id
    """, (idea_id,)).fetchall()
    has_voted = False
    if session.get("username"):
        user = db.execute("SELECT id FROM users WHERE username=?", (session["username"],)).fetchone()
        if user:
            has_voted = db.execute("SELECT 1 FROM votes WHERE user_id=? AND idea_id=?", (user["id"], idea_id)).fetchone() is not None
    db.close()
    return render_template("idea.html", idea=idea, comments=comments, has_voted=has_voted)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        db.close()
        if user and check_password_hash(user["password"], password):
            session["role"] = user["role"]
            session["username"] = user["username"]
            session["email"] = email
            flash("Welcome back!", "ok")
            return redirect(url_for("feed"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        db = get_db()
        if len(username) < 3:
            flash("Username must be at least 3 characters.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        elif db.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            flash("An account with that email already exists.", "error")
        elif db.execute("SELECT 1 FROM users WHERE LOWER(username)=LOWER(?)", (username,)).fetchone():
            flash("That username is already taken.", "error")
        else:
            db.execute("""
                INSERT INTO users (email, username, password, role, full_name, bio, avatar_url)
                VALUES (?, ?, ?, 'member', ?, '', '')
            """, (email, username, generate_password_hash(password), username))
            db.commit()
            session.update(role="member", username=username, email=email)
            flash("Account created successfully!", "ok")
            db.close()
            return redirect(url_for("feed"))
        db.close()
    return render_template("signup.html")


# ---------- MEMBER PAGES ----------
@app.route("/propose", methods=["GET", "POST"])
def propose():
    if not session.get("role"):
        return redirect(url_for("login"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "Project")
        if not title or not description:
            flash("Title and description are required.", "error")
        else:
            db = get_db()
            user = db.execute("SELECT id FROM users WHERE username=?", (session["username"],)).fetchone()
            db.execute("""
                INSERT INTO ideas (title, description, category, author_id, status)
                VALUES (?, ?, ?, ?, 'pending')
            """, (title, description, category, user["id"]))
            db.commit()
            db.close()
            flash("Idea submitted for review.", "ok")
            return redirect(url_for("my_ideas"))
    return render_template("propose.html")


@app.route("/my-ideas")
def my_ideas():
    if not session.get("role"):
        return redirect(url_for("login"))
    db = get_db()
    ideas = db.execute("""
        SELECT i.*,
               (SELECT COUNT(*) FROM comments c WHERE c.idea_id=i.id) AS comments
        FROM ideas i JOIN users u ON u.id=i.author_id
        WHERE u.username=? ORDER BY i.id DESC
    """, (session["username"],)).fetchall()
    db.close()
    return render_template("my_ideas.html", ideas=ideas)


@app.route("/my-ideas/<int:idea_id>/edit", methods=["POST"])
def edit_idea(idea_id):
    if not session.get("role"):
        return redirect(url_for("login"))
    db = get_db()
    idea = db.execute("""
        SELECT i.* FROM ideas i JOIN users u ON u.id=i.author_id
        WHERE i.id=? AND u.username=?
    """, (idea_id, session["username"])).fetchone()
    if idea is None:
        db.close()
        abort(403)
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", "")
    if title and description:
        db.execute("""
            UPDATE ideas SET title=?, description=?, category=?, status='pending',
                             published_at=NULL, is_featured=0, rejection_reason=NULL
            WHERE id=?
        """, (title, description, category, idea_id))
        flash("Idea updated and sent back for review.", "ok")
    else:
        flash("Title and description are required.", "error")
    db.commit()
    db.close()
    return redirect(url_for("my_ideas"))


@app.route("/my-ideas/<int:idea_id>/withdraw", methods=["POST"])
def withdraw_idea(idea_id):
    if not session.get("role"):
        return redirect(url_for("login"))
    db = get_db()
    idea = db.execute("""
        SELECT i.* FROM ideas i JOIN users u ON u.id=i.author_id
        WHERE i.id=? AND u.username=?
    """, (idea_id, session["username"])).fetchone()
    if idea is None:
        db.close()
        abort(403)
    db.execute("DELETE FROM ideas WHERE id=?", (idea_id,))
    db.commit()
    db.close()
    flash("Idea withdrawn.", "ok")
    return redirect(url_for("my_ideas"))


@app.route("/profile", methods=["GET", "POST"])
def profile():
    if not session.get("role"):
        return redirect(url_for("login"))
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE email=?", (session["email"],)).fetchone()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        if len(username) < 3:
            flash("Username must be at least 3 characters.", "error")
        elif db.execute("SELECT 1 FROM users WHERE LOWER(username)=LOWER(?) AND id<>?", (username, user["id"])).fetchone():
            flash("That username is already taken.", "error")
        else:
            db.execute("""
                UPDATE users SET full_name=?, username=?, bio=?, avatar_url=? WHERE id=?
            """, (request.form.get("full_name", "").strip(), username,
                  request.form.get("bio", "").strip(),
                  request.form.get("avatar_url", "").strip(), user["id"]))
            db.commit()
            session["username"] = username
            flash("Profile saved.", "ok")
            user = db.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
    db.close()
    return render_template("profile.html", user=user)


# ---------- ADMIN PAGE ----------
@app.route("/admin")
def admin():
    if session.get("role") != "admin":
        abort(403)
    db = get_db()
    pending = db.execute("""
        SELECT i.*, u.username AS author FROM ideas i JOIN users u ON u.id=i.author_id
        WHERE i.status='pending' ORDER BY i.id
    """).fetchall()
    published = db.execute("""
        SELECT i.* FROM ideas i WHERE i.status='approved' ORDER BY i.is_featured DESC, i.votes DESC
    """).fetchall()
    comments = db.execute("""
        SELECT c.*, u.username AS author FROM comments c JOIN users u ON u.id=c.author_id
        ORDER BY c.id DESC
    """).fetchall()
    db.close()
    return render_template("admin.html", pending=pending, published=published, comments=comments)


@app.route("/admin/idea/<int:idea_id>/<action>", methods=["POST"])
def admin_idea_action(idea_id, action):
    if session.get("role") != "admin":
        abort(403)
    db = get_db()
    idea = db.execute("SELECT * FROM ideas WHERE id=?", (idea_id,)).fetchone()
    if idea is None:
        db.close()
        abort(404)
    if action == "approve":
        db.execute("UPDATE ideas SET status='approved', published_at=?, rejection_reason=NULL WHERE id=?",
                   (date.today().isoformat(), idea_id))
        flash("Idea approved.", "ok")
    elif action == "reject":
        reason = request.form.get("reason", "").strip()
        if not reason:
            flash("A rejection reason is required.", "error")
        else:
            db.execute("UPDATE ideas SET status='rejected', published_at=NULL, rejection_reason=? WHERE id=?",
                       (reason, idea_id))
            flash("Idea rejected.", "ok")
    elif action == "feature":
        db.execute("UPDATE ideas SET is_featured=CASE WHEN is_featured=1 THEN 0 ELSE 1 END WHERE id=?", (idea_id,))
        flash("Featured status updated.", "ok")
    elif action == "archive":
        db.execute("UPDATE ideas SET status='archived', is_featured=0, published_at=NULL WHERE id=?", (idea_id,))
        flash("Idea archived.", "ok")
    else:
        db.close()
        abort(404)
    db.commit()
    db.close()
    return redirect(url_for("admin"))


@app.route("/admin/comment/<int:comment_id>/delete", methods=["POST"])
def delete_comment(comment_id):
    if session.get("role") != "admin":
        abort(403)
    db = get_db()
    db.execute("DELETE FROM comments WHERE id=?", (comment_id,))
    db.commit()
    db.close()
    flash("Comment deleted.", "ok")
    return redirect(url_for("admin"))


@app.route("/preview/<role>")
def preview(role):
    if role == "visitor":
        session.clear()
    elif role in ("member", "admin"):
        session["role"] = role
        session["username"] = "ahmed" if role == "member" else "admin"
        session["email"] = "ahmed@example.com" if role == "member" else "admin@example.com"
    return redirect(url_for("feed"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("feed"))


if __name__ == "__main__":
    app.run(debug=True)
