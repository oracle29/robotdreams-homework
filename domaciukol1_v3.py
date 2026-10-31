# Ověřeno s gemma 4 Q4 na llama cpp
# vrátí teplotu a factorial

import json

import math

import urllib.request

from openai import OpenAI

 

 

# ---------------------------------------------------------

# 1. CONNECT TO LLAMA.CPP

# ---------------------------------------------------------

 

client = OpenAI(
    base_url="http://192.168.0.35:8888/v1",
    api_key="12345"

)

 

model = client.models.list().data[0].id

 

 

# ---------------------------------------------------------

# 2. REAL PYTHON TOOL

# ---------------------------------------------------------

 

def calculate_factorial(number: int):

    print(f"\n[TOOL] Calculating factorial of {number}")

 

    if number < 0:

        return {

            "error": "Factorial is defined only for non-negative integers."

        }

 

    result = math.factorial(number)

 

    return {

        "number": number,

        "factorial": result

    }


# Prague coordinates
PRAGUE_LAT = 50.0755
PRAGUE_LON = 14.4378

# WMO weather codes used by Open-Meteo -> readable text
WEATHER_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "fog", 48: "depositing rime fog",
    51: "light drizzle", 53: "moderate drizzle", 55: "dense drizzle",
    61: "slight rain", 63: "moderate rain", 65: "heavy rain",
    71: "slight snow", 73: "moderate snow", 75: "heavy snow",
    80: "slight rain showers", 81: "moderate rain showers", 82: "violent rain showers",
    95: "thunderstorm", 96: "thunderstorm with slight hail", 99: "thunderstorm with heavy hail",
}


def get_weather():

    print("\n[TOOL] Getting current weather for Prague")

    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={PRAGUE_LAT}&longitude={PRAGUE_LON}"
        "&current=temperature_2m,apparent_temperature,relative_humidity_2m,"
        "wind_speed_10m,weather_code"
        "&timezone=Europe/Prague"
    )

    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": f"Weather service unavailable: {e}"}

    current = data["current"]

    return {
        "location": "Prague, Czech Republic",
        "time": current["time"],
        "temperature_c": current["temperature_2m"],
        "feels_like_c": current["apparent_temperature"],
        "humidity_percent": current["relative_humidity_2m"],
        "wind_speed_kmh": current["wind_speed_10m"],
        "conditions": WEATHER_CODES.get(current["weather_code"], "unknown"),
    }



 

# ---------------------------------------------------------

# 3. TOOL DEFINITION FOR THE LLM

# ---------------------------------------------------------

 

tools = [

    {

        "type": "function",

        "function": {

            "name": "calculate_factorial",

            "description": (

                "Calculate the factorial of a non-negative integer. "

                "Use this tool whenever the user asks for a factorial."

            ),

            "parameters": {

                "type": "object",

                "properties": {

                    "number": {

                        "type": "integer",

                        "description": "Number whose factorial should be calculated"

                    }

                },

                "required": ["number"]

            }

        }

    },

    {

        "type": "function",

        "function": {

            "name": "get_weather",

            "description": (

                "Get the current weather in Prague, Czech Republic. "

                "Use this tool whenever the user asks about the weather."

            ),

            "parameters": {

                "type": "object",

                "properties": {},

                "required": []

            }

        }

    }

]

 

 

# ---------------------------------------------------------

# 4. USER QUESTION

# ---------------------------------------------------------

 

messages = [

    {

        "role": "user",

        "content": "What is the factorial of 20? And what is the weather like in Prague right now?"

    }

]

 

 

# ---------------------------------------------------------

# 5. CALL GEMMA

# ---------------------------------------------------------

 

response = client.chat.completions.create(

    model=model,

    messages=messages,

    tools=tools,

    tool_choice="auto"

)

 

assistant_message = response.choices[0].message

 

 

# ---------------------------------------------------------

# 6. CHECK IF GEMMA REQUESTED A TOOL

# ---------------------------------------------------------

 

if assistant_message.tool_calls:

 

    messages.append(assistant_message)

 

    for tool_call in assistant_message.tool_calls:

 

        function_name = tool_call.function.name

 

        arguments = json.loads(

            tool_call.function.arguments

        )

 

        print("\n[LLM REQUESTED TOOL]")

        print("Tool:", function_name)

        print("Arguments:", arguments)

 

 

        # -------------------------------------------------

        # 7. ACTUALLY EXECUTE THE PYTHON TOOL

        # -------------------------------------------------

 

        if function_name == "calculate_factorial":

 

            tool_result = calculate_factorial(

                arguments["number"]

            )



        elif function_name == "get_weather":

            tool_result = get_weather()



        else:

 

            tool_result = {

                "error": f"Unknown tool: {function_name}"

            }

 

 

        print("\n[TOOL RESULT]")

        print(tool_result)

 

 

        # -------------------------------------------------

        # 8. RETURN RESULT TO GEMMA

        # -------------------------------------------------

 

        messages.append(

            {

                "role": "tool",

                "tool_call_id": tool_call.id,

                "content": json.dumps(tool_result)

            }

        )

 

 

    # -----------------------------------------------------

    # 9. LET GEMMA CREATE FINAL ANSWER

    # -----------------------------------------------------

 

    final_response = client.chat.completions.create(

        model=model,

        messages=messages,

        tools=tools

    )

 

    print("\n[FINAL ANSWER]")

    print(

        final_response.choices[0].message.content

    )

 

else:

 

    print("\n[MODEL DID NOT CALL A TOOL]")

    print(assistant_message.content)