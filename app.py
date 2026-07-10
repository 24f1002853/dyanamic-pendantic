from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from google import genai
import os
import json
from datetime import datetime

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DynamicRequest(BaseModel):
    text: str
    schema: dict


def convert_value(value, typ):
    if value is None:
        return None

    try:
        typ = typ.lower()

        if typ == "string":
            return str(value)

        elif typ == "integer":
            return int(value)

        elif typ == "float":
            return float(value)

        elif typ == "boolean":
            if isinstance(value, bool):
                return value
            return str(value).lower() in ["true", "yes", "1"]

        elif typ == "date":
            return datetime.fromisoformat(str(value)).date().isoformat()

        return value

    except:
        return None


@app.get("/")
def root():
    return {"status": "API Running"}


@app.post("/dynamic-extract")
def dynamic_extract(req: DynamicRequest):

    prompt = f"""
You are an information extraction system.

Extract ONLY the fields defined in the schema.

Text:
{req.text}

Schema:
{json.dumps(req.schema, indent=2)}

Rules:

1. Return ONLY JSON.
2. Return EXACTLY the schema keys.
3. No extra keys.
4. Missing values -> null.
5. Dates must be YYYY-MM-DD.
6. Integers and floats must be JSON numbers.
7. Booleans must be true/false.
8. No markdown.
"""

    try:

        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt
        )

        answer = response.text.strip()

        answer = answer.replace("```json", "")
        answer = answer.replace("```", "")
        answer = answer.strip()

        data = json.loads(answer)

        result = {}

        for key, typ in req.schema.items():
            result[key] = convert_value(
                data.get(key),
                typ
            )

        return result

    except Exception:

        result = {}

        for key in req.schema:
            result[key] = None

        return result