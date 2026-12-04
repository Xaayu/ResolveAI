import os

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel
from google.genai import types

load_dotenv()


class ConnectionCheck(BaseModel):
    connected: bool
    message: str


def main():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Confirm that the connection works. Keep the message short.",
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ConnectionCheck,
            temperature=0,
        ),
    )

    result = response.parsed

    if result is None:
        raise RuntimeError("Gemini returned no parsed structured response.")

    print("Gemini API connection successful.")
    print(result.model_dump())


if __name__ == "__main__":
    main()