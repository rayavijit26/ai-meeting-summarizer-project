import os
import csv
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from groq import Groq
from pydub import AudioSegment
from pymongo import MongoClient
import resend   # RESEND Email Service

# -----------------------------
# Load environment variables
# -----------------------------
load_dotenv()
GROQ_KEY = os.getenv("GROQ_API_KEY")
RESEND_KEY = os.getenv("RESEND_API_KEY")
MONGO_URI = os.getenv("MONGO_URI")    # mongodb://localhost:27017/

if not GROQ_KEY:
    raise RuntimeError("GROQ_API_KEY missing in .env file")
if not RESEND_KEY:
    raise RuntimeError("RESEND_API_KEY missing in .env file")
if not MONGO_URI:
    raise RuntimeError("MONGO_URI missing in .env file")

groq_client = Groq(api_key=GROQ_KEY)
resend.api_key = RESEND_KEY

# -----------------------------
# MongoDB Setup
# -----------------------------
try:
    client = MongoClient(MONGO_URI)
    db = client["meeting_ai"]
    collection = db["meetings"]
    print("🟢 MongoDB Connected Successfully!")
except Exception as e:
    print("❌ MongoDB Connection Error:", e)

# -----------------------------
# Flask Setup
# -----------------------------
app = Flask(__name__)
CORS(app)

CSV_FILE = "storage/logs.csv"

# -----------------------------
# Convert WEBM → WAV
# -----------------------------
def convert_webm_to_wav(input_path, output_path):
    audio = AudioSegment.from_file(input_path, format="webm")
    audio.export(output_path, format="wav")

# -----------------------------
# Save to MongoDB
# -----------------------------
def save_to_mongo(email, summary, transcript):
    entry = {
        "email": email,
        "summary": summary,
        "transcript": transcript,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    collection.insert_one(entry)
    print("🟢 Saved to MongoDB")

# -----------------------------
# Save to CSV
# -----------------------------
def log_to_csv(email, summary, date_now):
    os.makedirs("storage", exist_ok=True)
    file_exists = os.path.exists(CSV_FILE)

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["email", "summary", "date"])
        writer.writerow([email, summary, date_now])

    print("📄 Logged to CSV!")

# -----------------------------
# Send Email via Resend
# -----------------------------
def send_email_resend(to_email, summary, transcript, date_now):
    html_body = f"""
    <h2>Your Meeting Summary</h2>
    <p><b>Summary:</b><br>{summary}</p>
    <p><b>Transcript:</b><br>{transcript}</p>
    <p><b>Time:</b> {date_now}</p>
    <br><p>Regards,<br>TEAM VISION7</p>
    """

    try:
        resend.Emails.send({
            "from": "TEAM VISION7 <onboarding@resend.dev>",
            "to": to_email,
            "subject": "Your Meeting Summary",
            "html": html_body
        })
        print("📧 Email sent successfully via Resend!")
    except Exception as e:
        print("❌ Error sending email via Resend:", e)

# -----------------------------
# UPLOAD ROUTE
# -----------------------------
@app.route("/upload", methods=["POST"])
def upload():
    try:
        email = request.form.get("email", "")
        audio_file = request.files.get("file")

        if not audio_file:
            return jsonify({"ok": False, "error": "No audio sent"}), 400

        # Save webm
        webm_path = "meeting.webm"
        audio_file.save(webm_path)

        # Convert to wav
        wav_path = "meeting.wav"
        convert_webm_to_wav(webm_path, wav_path)

        # 🔹 TRANSCRIBE
        with open(wav_path, "rb") as f:
            transcript_raw = groq_client.audio.transcriptions.create(
                file=f,
                model="whisper-large-v3",
                response_format="text"
            )
        transcript = str(transcript_raw).strip()

        # 🔹 SUMMARIZE
        summary_response = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "Create a clean bullet-point meeting summary."},
                {"role": "user", "content": transcript}
            ]
        )
        summary = summary_response.choices[0].message.content.strip()

        date_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Save in MongoDB
        save_to_mongo(email, summary, transcript)

        # Save CSV
        log_to_csv(email, summary, date_now)

        # Send email
        send_email_resend(email, summary, transcript, date_now)

        return jsonify({
            "ok": True,
            "summary": summary,
            "transcript": transcript
        })

    except Exception as e:
        print("🛑 ERROR in /upload route:", e)
        return jsonify({"ok": False, "error": str(e)}), 500

# -----------------------------
# CHATBOT ROUTE
# -----------------------------
@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.json
        transcript = str(data.get("transcript", "")).strip()
        question = str(data.get("question", "")).strip()

        if not transcript:
            return jsonify({"answer": "⚠ No transcript found."})
        if not question:
            return jsonify({"answer": "⚠ Please ask a question."})

        prompt = f"""
You are an AI meeting assistant.
Answer based ONLY on this transcript:

Transcript:
{transcript}

Question:
{question}
"""

        response = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "Helpful AI assistant."},
                {"role": "user", "content": prompt}
            ]
        )

        answer = response.choices[0].message.content.strip()
        return jsonify({"answer": answer})

    except Exception as e:
        print("🛑 CHAT ROUTE ERROR:", e)
        return jsonify({"answer": "⚠ Server error."})

# -----------------------------
# GET ALL DATA (MongoDB)
# -----------------------------
@app.route("/data", methods=["GET"])
def get_data():
    try:
        records = list(collection.find({}, {"_id": 0}))
        return jsonify(records)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# -----------------------------
# RUN SERVER
# -----------------------------
if __name__ == "__main__":
    print("🚀 Backend running at http://127.0.0.1:5000")
    app.run(port=5000, debug=False, use_reloader=False)
