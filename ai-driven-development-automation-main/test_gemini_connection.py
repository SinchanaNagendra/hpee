# test_gemini_connection.py
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

# Configuration
api_key = os.getenv("GEMINI_API_KEY")
base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
model_name = "gemini-2.5-flash"  # Or "gemini-1.5-pro"

def test_connection():
    if not api_key:
        print("❌ Error: GEMINI_API_KEY not found in .env file.")
        return

    try:
        # Initialize client
        client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )

        print(f"🔄 Attempting to connect to {model_name}...")

        # Simple completion request
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a helpful coding assistant."},
                {"role": "user", "content": "Write a Python function that adds two numbers."}
            ],
            max_tokens=100
        )

        print("\n✅ Connection Successful!")
        print("-" * 20)
        print("Response:")
        print(response.choices[0].message.content)
        print("-" * 20)

    except Exception as e:
        print(f"\n❌ Connection Failed: {e}")

if __name__ == "__main__":
    test_connection()