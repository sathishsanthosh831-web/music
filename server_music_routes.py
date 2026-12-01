# Add this to your Flask server (app.py). Needs: pip install flask-cors
# Songs are saved in the "music" folder next to this file (put it on the SD card if you want).
import os, sqlite3, time, uuid
from flask import request, jsonify, send_from_directory, abort
from flask_cors import CORS

API_KEY   = "81f08b1522ce747667443a0c5f41aab3"
MUSIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "music")
DB_PATH   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "music.db")
MAX_BYTES = 25 * 1024 * 1024
ALLOWED   = {".mp3", ".m4a", ".wav", ".ogg", ".aac", ".flac", ".opus"}
os.makedirs(MUSIC_DIR, exist_ok=True)

# After: app = Flask(__name__)
# CORS(app)   # lets your GitHub Pages site call this server
# app.config["MAX_CONTENT_LENGTH"] = MAX_BYTES + 1024 * 1024

def db():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS songs(id TEXT PRIMARY KEY, title TEXT, filename TEXT, size INTEGER, created REAL)")
    return c

def key_ok():
    k = request.headers.get("X-API-Key") or request.args.get("key")
    return k == API_KEY

@app.route("/api/music/list")
def music_list():
    if not key_ok(): abort(401)
    with db() as c:
        rows = c.execute("SELECT id,title,size FROM songs ORDER BY created DESC").fetchall()
    return jsonify([dict(r) for r in rows])

@app.route("/api/music/upload", methods=["POST"])
def music_upload():
    if not key_ok(): abort(401)
    f = request.files.get("file")
    if not f: return "No file", 400
    ext = os.path.splitext(f.filename or "")[1].lower()
    if ext not in ALLOWED: return "Only audio files are allowed", 400
    sid = uuid.uuid4().hex
    name = sid + ext
    path = os.path.join(MUSIC_DIR, name)
    f.save(path)
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        os.remove(path); return "File too big", 413
    title = (request.form.get("title") or f.filename or "Untitled")[:120]
    with db() as c:
        c.execute("INSERT INTO songs VALUES(?,?,?,?,?)", (sid, title, name, size, time.time()))
    return jsonify({"id": sid, "title": title}), 201

@app.route("/api/music/stream/<sid>")
def music_stream(sid):
    if not key_ok(): abort(401)
    with db() as c:
        r = c.execute("SELECT filename FROM songs WHERE id=?", (sid,)).fetchone()
    if not r: abort(404)
    # conditional=True enables Range requests so seeking works
    return send_from_directory(MUSIC_DIR, r["filename"], conditional=True)
