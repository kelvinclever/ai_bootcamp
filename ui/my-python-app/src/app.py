from flask import Flask, request, jsonify
from flask_cors import CORS
import json

# Import your chatbot logic
from chatbot import ConversationMemory, call_openai, build_system_prompt
from openai import OpenAI

API_KEY = "sk-..."  # Or load from .env using python-dotenv
client = OpenAI(api_key=API_KEY)

memory = ConversationMemory()
memory.name = "User"  # Default, can be updated by frontend
memory.role = "student"

app = Flask(__name__)
CORS(app)  # Allow JS frontend to call this API

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    user_input = data.get("message", "")
    
    if not user_input:
        return jsonify({"response": "Please type a message."})

    # Add user message
    memory.set_system(build_system_prompt(memory))
    memory.add_user(user_input)

    # Call OpenAI function
    response_text, _ = call_openai(memory, client)

    return jsonify({"response": response_text})

@app.route("/set_user", methods=["POST"])
def set_user():
    data = request.json
    memory.name = data.get("name", "User")
    memory.role = data.get("role", "student")
    return jsonify({"status": "ok", "name": memory.name, "role": memory.role})

if __name__ == "__main__":
    app.run(debug=True)