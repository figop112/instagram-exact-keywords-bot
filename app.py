
import os
import re
import logging
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "change-me")
ACCESS_TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
GRAPH_API_VERSION = os.getenv("GRAPH_API_VERSION", "vXX.X")

# ТОЛЬКО 4 заданные ключевые фразы
RULES = [
    (
        "Оборудование",
        "Здравствуйте, ловите гайд по оборудованию с торгов https://drive.google.com/file/d/1EjEKLl2G3oVyuHYHmbqGQUrjK3jFy7p-/view?usp=drivesdk 🩷"
    ),
    (
        "Обучение",
        "Здравствуйте 🌹 Цены на обучение здесь https://torgi-expert1.ru/special"
    ),
    (
        "Тест драйв",
        "Здравствуйте, про тест-драйв здесь: https://torgi-expert1.ru/test?utm_source=taplink&fbclid=PARlRTSAVUHN1leHRuA2FlbQIxMQBwZG9mAmZkaWQWURYBkn1DsVDbilNzru-S3Mq_WB1723NydGMGYXBwX2lkDzEyNDAyNDU3NDI4NzQxNAABp2PUJksny3hbqNcVz6VSsUGRncnJzOj6fdojI5D3FkUKbiHjpFRpaVvm5iO6_aem_v5P71bJiSEK6FaPVbWQMHg"
    ),
    (
        "Какой процент?",
        "Здравствуйте. Подготовка документов, подача заявки, участие в торгах 4-5 тыс руб + в случае победы комиссия, которая будет зависеть от цены лота🌹"
    ),
]

def find_reply(comment):
    text = (comment or "").casefold()

    for keyword, reply in RULES:
        pattern = r"(?<!\w)" + re.escape(keyword.casefold()) + r"(?!\w)"
        if re.search(pattern, text):
            return keyword, reply

    return None, None


def send_private_reply(comment_id, message):
    if not ACCESS_TOKEN:
        raise RuntimeError("Instagram token is missing")

    if GRAPH_API_VERSION == "vXX.X":
        raise RuntimeError("Set the actual Graph API version")

    url = (
        f"https://graph.facebook.com/"
        f"{GRAPH_API_VERSION}/{comment_id}/private_replies"
    )

    response = requests.post(
        url,
        data={
            "message": message,
            "access_token": ACCESS_TOKEN
        },
        timeout=20
    )

    response.raise_for_status()
    return response.json()


@app.route("/", methods=["GET"])
def home():
    return "Instagram comment bot is running."


@app.route("/webhook", methods=["GET"])
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge or "", 200

    return "Verification failed", 403


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(silent=True) or {}

    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})

            comment_id = value.get("id") or value.get("comment_id")
            comment = value.get("text", "")

            if not comment_id or not comment:
                continue

            keyword, reply = find_reply(comment)

            if reply:
                try:
                    send_private_reply(comment_id, reply)
                    logging.info("Reply sent for: %s", keyword)
                except Exception:
                    logging.exception("Reply failed")

    return jsonify({"status": "received"}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
