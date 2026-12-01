import os
from flask import Flask, request, jsonify, session
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import AzureCliCredential

load_dotenv()

app = Flask(__name__, static_folder="static")
app.secret_key = os.environ["FLASK_SECRET_KEY"]

PROJECT_ENDPOINT = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
AGENT_NAME = os.environ["AGENT_NAME"]

credential = AzureCliCredential()

project_client = AIProjectClient(
    endpoint=PROJECT_ENDPOINT,
    credential=credential
)

openai_client = project_client.get_openai_client()


@app.route("/")
def index():
    return app.send_static_file("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify({"error": "Escribe un mensaje."}), 400

    try:
        if "conversation_id" not in session:
            conversation = openai_client.conversations.create()
            session["conversation_id"] = conversation.id

        response = openai_client.responses.create(
            conversation=session["conversation_id"],
            input=message,
            extra_body={
                "agent_reference": {
                    "name": AGENT_NAME,
                    "type": "agent_reference"
                }
            }
        )

        return jsonify({
            "response": response.output_text
        })

    except Exception as e:
        app.logger.exception("Error en Foundry")
        return jsonify({
            "error": str(e)
        }), 500


@app.route("/api/reset", methods=["POST"])
def reset():
    session.pop("conversation_id", None)

    return jsonify({
        "success": True
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)