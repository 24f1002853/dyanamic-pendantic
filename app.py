from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from dotenv import load_dotenv
from dateutil import parser
import os
import json

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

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


def convert_value(value, datatype):

    if value is None:
        return None

    try:

        datatype = datatype.lower()

        if datatype == "string":
            return str(value)

        elif datatype == "integer":
            return int(value)

        elif datatype == "float":
            return float(value)

        elif datatype == "boolean":
            if isinstance(value, bool):
                return value
            return str(value).lower() in ["true", "yes", "1"]

        elif datatype == "date":
            return parser.parse(str(value)).date().isoformat()

        else:
            return value

    except:
        return None


@app.get("/")
def home():
    return {"status": "API Running"}


@app.post("/dynamic-extract")
def dynamic_extract(req: DynamicRequest):

    prompt = f"""
Extract information from the text.

Return ONLY valid JSON.

Text:

{req.text}

Schema:

{json.dumps(req.schema, indent=2)}

Rules:

1. Return EXACTLY the schema keys.
2. Do NOT return extra keys.
3. Missing values -> null.
4. Dates -> YYYY-MM-DD.
5. Integers -> JSON integer.
6. Floats -> JSON number.
7. Booleans -> true/false.
8. No markdown.
"""

    try:

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt
        )

        answer = response.text.strip()

        answer = answer.replace("```json", "")
        answer = answer.replace("```", "")
        answer = answer.strip()

        data = json.loads(answer)

        result = {}

        for key, datatype in req.schema.items():
            result[key] = convert_value(
                data.get(key),
                datatype
            )

        return result

    

    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
        "error": str(e)
         }
