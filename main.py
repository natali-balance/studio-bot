import os
import requests
from flask import Flask, request, jsonify
import anthropic

app = Flask(__name__)

WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.environ.get("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "studio_bot_2024")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")

SYSTEM_PROMPT = """אתה סוכן שירות לקוחות של סטודיו לפילאטיס/יוגה/כושר.
ענה תמיד בעברית, בסגנון חם וידידותי.
תן תשובות קצרות וממוקדות — עד 3 משפטים.

פרטי הסטודיו:
- שם: הסטודיו של נטלי
- סוג: פילאטיס, יוגה, כושר
- שעות: ראשון-שישי 7:00-21:00
- מחירון: מנוי חודשי 350₪, 10 כניסות 280₪, שיעור בודד 60₪
- ביטולים: עד 4 שעות לפני השיעור

אם שאלו משהו שאינך יודע — אמור שתבדוק ותחזור עם תשובה."""

def send_whatsapp_message(to, message):
    url = f"https://graph.facebook.com/v18.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message}
    }
    requests.post(url, headers=headers, json=data)

def get_ai_response(user_message):
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}]
    )
    return message.content[0].text

@app.route("/webhook", methods=["GET"])
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Forbidden", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    try:
        entry = data["entry"][0]
        changes = entry["changes"][0]
        value = changes["value"]
        if "messages" in value:
            message = value["messages"][0]
            from_number = message["from"]
            if message["type"] == "text":
                user_text = message["text"]["body"]
                ai_response = get_ai_response(user_text)
                send_whatsapp_message(from_number, ai_response)
    except Exception as e:
        print(f"Error: {e}")
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
