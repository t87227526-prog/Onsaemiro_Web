from flask import Flask, render_template, request, jsonify, session, redirect
import sqlite3
import google.generativeai as genai

app = Flask(__name__)

app.secret_key = "온새미로_secret_key"

# Gemini API 설정
genai.configure(
    api_key="AQ.Ab8RN6Lun7ssR9HjT4A-aMdpe4UPdGfPuis7fu2zqETTwMVJwg"
)

ADMIN_PASSWORD = "1234"

@app.route("/admin")
def admin():

    return render_template("admin_login.html")

@app.route("/admin_login", methods=["POST"])
def admin_login():

    password = request.form["password"]

    if password == ADMIN_PASSWORD:

        session["admin"] = True

        return redirect("/admin_home")

    return "비밀번호가 틀렸습니다."

@app.route("/admin_home")
def admin_home():

    if not session.get("admin"):

        return redirect("/admin")

    return render_template("admin_home.html")

@app.route("/admin_posts")
def admin_posts():

    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()

    posts = conn.execute("""
        SELECT *
        FROM posts
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin_posts.html",
        posts=posts
    )

@app.route("/admin_delete/<int:id>")
def admin_delete(id):

    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()

    conn.execute(
        "DELETE FROM posts WHERE id=?",
        (id,)
    )

    conn.execute(
        "DELETE FROM comments WHERE post_id=?",
        (id,)
    )

    conn.execute(
        "DELETE FROM likes WHERE post_id=?",
        (id,)
    )

    conn.commit()

    conn.close()

    return redirect("/admin_posts")

DATABASE = "database.db"

def get_db():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    return conn

def init_db():

    conn = get_db()
    cur = conn.cursor()

    # 게시글 테이블
    cur.execute("""
        CREATE TABLE IF NOT EXISTS posts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nickname TEXT,
            title TEXT,
            content TEXT,
            views INTEGER DEFAULT 0,
            likes INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 댓글 테이블
    cur.execute("""
        CREATE TABLE IF NOT EXISTS comments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER,
            nickname TEXT,
            comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 공감 테이블
    cur.execute("""
        CREATE TABLE IF NOT EXISTS likes(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER,
            nickname TEXT
        )
    """)

    # 전문가 상담 신청 테이블
    cur.execute("""
        CREATE TABLE IF NOT EXISTS expert_requests(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nickname TEXT,
            title TEXT,
            content TEXT,
            hope_date TEXT,
            status TEXT DEFAULT '접수',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )   
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS peer_messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room TEXT,
            sender TEXT,
            message TEXT,
            status TEXT DEFAULT '상담 중',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 또래 상담 상태 테이블
    cur.execute("""
        CREATE TABLE IF NOT EXISTS peer_rooms(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room TEXT,
            status TEXT DEFAULT '상담 중'
        )
    """)

    conn.commit()
    conn.close()

@app.route("/peer_end/<room>")
def peer_end(room):

    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()

    conn.execute("""
        UPDATE peer_rooms
        SET status='상담 완료'
        WHERE room=?
    """,(room,))

    conn.commit()
    conn.close()

    return redirect(f"/peer_chat/{room}")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/home", methods=["POST"])
def home():

    nickname = request.form["nickname"]

    session["nickname"] = nickname

    return render_template(
        "home.html",
        nickname=nickname
    )

@app.route("/menu")
def menu():

    nickname = session.get("nickname", "사용자")

    return render_template(
        "home.html",
        nickname=nickname
    )

@app.route("/ai")
def ai():
    return render_template("ai.html")

@app.route("/board")
def board():

    conn = get_db()

    posts = conn.execute("""
        SELECT *
        FROM posts
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "board.html",
        posts=posts
    )

@app.route("/comment/<int:id>", methods=["POST"])
def comment(id):

    comment_text = request.form["comment"]

    nickname = session.get("nickname", "익명")

    conn = get_db()

    conn.execute(
        """
        INSERT INTO comments
        (post_id, nickname, comment)
        VALUES (?, ?, ?)
        """,
        (id, nickname, comment_text)
    )

    conn.commit()
    conn.close()

    return redirect(f"/post/{id}")

@app.route("/write")
def write():

    return render_template("write.html")

@app.route("/write", methods=["POST"])
def write_post():

    title = request.form["title"]

    content = request.form["content"]

    nickname = session.get("nickname", "익명")

    conn = get_db()

    conn.execute("""

        INSERT INTO posts
        (nickname,title,content)

        VALUES (?,?,?)

    """,(nickname,title,content))

    conn.commit()

    conn.close()

    return redirect("/board")

@app.route("/post/<int:id>")
def post_detail(id):

    conn = get_db()

    count = request.args.get("count", "1")

    if count == "1":
        conn.execute(
            "UPDATE posts SET views = views + 1 WHERE id=?",
            (id,)
        )
        conn.commit()

    # 게시글 가져오기
    post = conn.execute(
        "SELECT * FROM posts WHERE id=?",
        (id,)
    ).fetchone()

    # 댓글 가져오기
    comments = conn.execute(
        """
        SELECT *
        FROM comments
        WHERE post_id=?
        ORDER BY id ASC
        """,
        (id,)
    ).fetchall()

    conn.close()

    return render_template(
        "detail.html",
        post=post,
        comments=comments
    )

@app.route("/delete/<int:id>")
def delete_post(id):

    nickname = session.get("nickname")

    conn = get_db()

    post = conn.execute(
        "SELECT * FROM posts WHERE id=?",
        (id,)
    ).fetchone()

    if post["nickname"] != nickname:

        conn.close()

        return "삭제 권한이 없습니다."

    conn.execute(
        "DELETE FROM posts WHERE id=?",
        (id,)
    )

    conn.execute(
        "DELETE FROM comments WHERE post_id=?",
        (id,)
    )

    conn.execute(
        "DELETE FROM likes WHERE post_id=?",
        (id,)
    )

    conn.commit()

    conn.close()

    return redirect("/board")

@app.route("/comment_delete/<int:id>/<int:post_id>")
def comment_delete(id, post_id):

    nickname = session.get("nickname", "익명")

    conn = get_db()

    comment = conn.execute(
        """
        SELECT *
        FROM comments
        WHERE id=?
        """,
        (id,)
    ).fetchone()

    if comment["nickname"] != nickname:
        conn.close()
        return "삭제 권한이 없습니다."

    conn.execute(
        """
        DELETE FROM comments
        WHERE id=?
        """,
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect(f"/post/{post_id}")

@app.route("/like/<int:id>")
def like_post(id):

    nickname = session.get("nickname", "익명")

    conn = get_db()

    # 이미 공감했는지 확인
    check = conn.execute(
        """
        SELECT *
        FROM likes
        WHERE post_id=? AND nickname=?
        """,
        (id, nickname)
    ).fetchone()

    if check is None:

        # 공감 수 증가
        conn.execute(
            """
            UPDATE posts
            SET likes = likes + 1
            WHERE id=?
            """,
            (id,)
        )

        # 공감 기록 저장
        conn.execute(
            """
            INSERT INTO likes(post_id, nickname)
            VALUES(?,?)
            """,
            (id, nickname)
        )

        conn.commit()

    conn.close()

    return redirect(f"/post/{id}?count=0")

@app.route("/peer")
def peer():

    nickname = session.get("nickname", "익명")

    conn = get_db()

    messages = conn.execute("""
        SELECT *
        FROM peer_messages
        WHERE room=?
        ORDER BY id ASC
    """, (nickname,)).fetchall()

    conn.close()

    return render_template(
        "peer.html",
        messages=messages
    )

@app.route("/peer_send", methods=["POST"])
def peer_send():

    nickname = session.get("nickname", "익명")

    message = request.form["message"]

    conn = get_db()


    # 상담방이 없으면 생성
    check = conn.execute("""
        SELECT *
        FROM peer_rooms
        WHERE room=?
    """,(nickname,)).fetchone()


    if check is None:

        conn.execute("""
            INSERT INTO peer_rooms(room)
            VALUES(?)
        """,(nickname,))


    # 메시지 저장
    conn.execute("""
        INSERT INTO peer_messages
        (room, sender, message)
        VALUES (?, ?, ?)
    """, (nickname, nickname, message))


    conn.commit()

    conn.close()


    return "OK"


@app.route("/expert")
def expert():
    return render_template("expert.html")


@app.route("/comfort")
def comfort():
    return render_template("comfort.html")


@app.route("/history")
def history():

    nickname = session.get("nickname", "익명")

    conn = get_db()

    requests = conn.execute("""
        SELECT *
        FROM expert_requests
        WHERE nickname=?
        ORDER BY id DESC
    """, (nickname,)).fetchall()

    conn.close()

    return render_template(
        "history.html",
        requests=requests
    )

@app.route("/chat", methods=["POST"])
def chat():

    message = request.json["message"]

    model = genai.GenerativeModel(
        "gemini-2.0-flash"
    )

    response = model.generate_content(message)

    return jsonify({
        "reply": response.text
    })

@app.route("/expert_apply", methods=["POST"])
def expert_apply():

    nickname = session.get("nickname", "익명")

    title = request.form["title"]
    content = request.form["content"]
    hope_date = request.form["hope_date"]

    conn = get_db()

    conn.execute("""
        INSERT INTO expert_requests
        (nickname, title, content, hope_date)
        VALUES (?, ?, ?, ?)
    """, (nickname, title, content, hope_date))

    conn.commit()
    conn.close()

    return """
    <script>
    alert("상담 신청이 완료되었습니다.");
    location.href="/menu";
    </script>
    """

@app.route("/my_expert")
def my_expert():

    nickname = session.get("nickname", "익명")

    conn = get_db()

    requests = conn.execute("""
        SELECT *
        FROM expert_requests
        WHERE nickname=?
        ORDER BY id DESC
    """, (nickname,)).fetchall()

    conn.close()

    return render_template(
        "my_expert.html",
        requests=requests
    )

@app.route("/admin_expert")
def admin_expert():

    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()

    requests = conn.execute("""
        SELECT *
        FROM expert_requests
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin_expert.html",
        requests=requests
    )

@app.route("/admin_peer")
def admin_peer():

    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()

    rooms = conn.execute("""
        SELECT *
        FROM peer_rooms
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "admin_peer.html",
        rooms=rooms
    )

@app.route("/peer_chat/<room>")
def peer_chat(room):

    nickname = session.get("nickname", "익명")


    # 관리자거나 본인 상담방만 접근 가능
    if not session.get("admin") and nickname != room:

        return "접근 권한이 없습니다."


    conn = get_db()

    status = conn.execute("""
        SELECT status
        FROM peer_rooms
        WHERE room=?
    """,(room,)).fetchone()
    print(status["status"])


    messages = conn.execute("""
        SELECT *
        FROM peer_messages
        WHERE room=?
        ORDER BY id ASC
    """, (room,)).fetchall()


    conn.close()


    return render_template(
    "peer_chat.html",
    room=room,
    messages=messages,
    status=status["status"]
)

@app.route("/peer_reply/<room>", methods=["POST"])
def peer_reply(room):

    if not session.get("admin"):
        return redirect("/admin")

    message = request.form["message"]

    conn = get_db()

    conn.execute("""
        INSERT INTO peer_messages
        (room, sender, message)
        VALUES (?, ?, ?)
    """, (room, "또래상담사", message))

    conn.commit()
    conn.close()

    return redirect(f"/peer_chat/{room}")

@app.route("/peer_messages/<room>")
def get_peer_messages(room):

    conn = get_db()

    messages = conn.execute("""
        SELECT *
        FROM peer_messages
        WHERE room=?
        ORDER BY id ASC
    """, (room,)).fetchall()

    conn.close()

    return jsonify([
        {
            "sender": m["sender"],
            "message": m["message"]
        }
        for m in messages
    ])

@app.route("/peer_history")
def peer_history():

    nickname = session.get("nickname", "익명")

    conn = get_db()

    rooms = conn.execute("""
        SELECT *
        FROM peer_rooms
        WHERE room=?
        ORDER BY id DESC
    """, (nickname,)).fetchall()

    conn.close()

    return render_template(
        "peer_history.html",
        rooms=rooms
    )

@app.route("/expert_complete/<int:id>")
def expert_complete(id):

    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()

    conn.execute("""
        UPDATE expert_requests
        SET status='상담 완료'
        WHERE id=?
    """, (id,))

    conn.commit()

    conn.close()

    return redirect("/admin_expert")

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=10000)