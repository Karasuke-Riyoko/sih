"""
Teaching-to-Reel Generator: Backend Flask Application.
Serves the web studio interface, verified teachings API, guardrail validator,
and export services.
"""

import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from flask import Flask, jsonify, request, send_from_directory, Response
from teachings_db import get_all_teachings, get_teaching_by_id, verify_custom_quote, KNOWN_MISATTRIBUTIONS
from reel_engine import generate_reel_content, LANGUAGE_NAMES

app = Flask(__name__, static_folder="static", static_url_path="")

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/css/<path:path>")
def send_css(path):
    return send_from_directory(os.path.join(app.static_folder, "css"), path)

@app.route("/js/<path:path>")
def send_js(path):
    return send_from_directory(os.path.join(app.static_folder, "js"), path)

@app.route("/static/<path:path>")
def send_static(path):
    return send_from_directory(app.static_folder, path)

@app.route("/api/teachings", methods=["GET"])
def api_teachings():
    """Returns all verified canonical teachings."""
    return jsonify({
        "status": "success",
        "count": len(get_all_teachings()),
        "teachings": get_all_teachings()
    })

@app.route("/api/teaching/<teaching_id>", methods=["GET"])
def api_teaching_detail(teaching_id):
    t = get_teaching_by_id(teaching_id)
    if not t:
        return jsonify({"status": "error", "message": "Teaching not found"}), 404
    return jsonify({"status": "success", "teaching": t})

@app.route("/api/verify_quote", methods=["POST"])
def api_verify_quote():
    """
    Guardrail Verification Endpoint: Checks if a quote is authentic CWSV,
    or a known social media misattribution.
    """
    data = request.get_json() or {}
    quote_text = data.get("quote", "").strip()
    if not quote_text:
        return jsonify({"status": "error", "message": "No quote provided"}), 400
        
    verification = verify_custom_quote(quote_text)
    return jsonify({
        "status": "success",
        "input_quote": quote_text,
        "verification": verification
    })

@app.route("/api/languages", methods=["GET"])
def api_languages():
    return jsonify({
        "status": "success",
        "languages": LANGUAGE_NAMES
    })

@app.route("/api/generate_reel", methods=["POST"])
def api_generate_reel():
    """Generates complete 30-60s vertical video reel script with visuals and subtitles."""
    data = request.get_json() or {}
    
    teaching_id = data.get("teaching_id", "courage_fear_v1")
    duration_sec = int(data.get("duration_sec", 45))
    language = data.get("language", "en")
    tone = data.get("tone", "Energetic & Motivational")
    persona = data.get("persona", "College Student / Youth")
    custom_situation = data.get("custom_situation")
    custom_quote = data.get("custom_quote")
    custom_source = data.get("custom_source")
    api_key = data.get("api_key")
    
    reel_data = generate_reel_content(
        teaching_id=teaching_id,
        duration_sec=duration_sec,
        language=language,
        tone=tone,
        custom_situation=custom_situation,
        persona=persona,
        api_key=api_key,
        custom_quote=custom_quote,
        custom_source=custom_source
    )
    
    return jsonify(reel_data)

@app.route("/api/export/srt", methods=["POST"])
def api_export_srt():
    """Generates and downloads .srt subtitle file."""
    data = request.get_json() or {}
    srt_content = data.get("srt_content", "")
    filename = data.get("filename", "reel_subtitles.srt")
    
    return Response(
        srt_content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )

if __name__ == "__main__":
    print("================================================================")
    print(" [VivekReels] Swami Vivekananda: Teaching-to-Reel Generator")
    print(" Local Web App running at: http://127.0.0.1:5000")
    print("================================================================")
    app.run(host="127.0.0.1", port=5000, debug=False)
