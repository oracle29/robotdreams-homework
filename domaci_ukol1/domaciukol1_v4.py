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
# 2. REAL PYTHON TOOLS
# ---------------------------------------------------------

def calculate_factorial(number: int):
    print(f"\n[TOOL] Calculating factorial of {number}")

    if number < 0:
        return {"error": "Factorial is defined only for non-negative integers."}

    return {"number": number, "factorial": math.factorial(number)}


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


# Map tool name -> Python function (easy to add more tools)
AVAILABLE_TOOLS = {
    "calculate_factorial": calculate_factorial,
    "get_weather": get_weather,
}


# ---------------------------------------------------------
# 3. TOOL DEFINITIONS FOR THE LLM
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
# 4. RUN ONE TOOL CALL
# ---------------------------------------------------------

def run_tool(tool_call):
    function_name = tool_call.function.name

    try:
        arguments = json.loads(tool_call.function.arguments or "{}")
    except json.JSONDecodeError:
        arguments = {}

    print("\n[LLM REQUESTED TOOL]")
    print("Tool:", function_name)
    print("Arguments:", arguments)

    function = AVAILABLE_TOOLS.get(function_name)

    if function is None:
        result = {"error": f"Unknown tool: {function_name}"}
    else:
        try:
            result = function(**arguments)
        except Exception as e:
            result = {"error": f"Tool failed: {e}"}

    print("\n[TOOL RESULT]")
    print(result)

    return result


# ---------------------------------------------------------
# 5. ASK THE LLM - IT DECIDES IF A TOOL IS NEEDED
# ---------------------------------------------------------

def ask_llm(messages, max_rounds=5):
    for _ in range(max_rounds):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )

        assistant_message = response.choices[0].message

        # No tool requested -> this is the final answer
        if not assistant_message.tool_calls:
            messages.append({"role": "assistant", "content": assistant_message.content})
            return assistant_message.content

        # Tool(s) requested -> run them and send results back
        messages.append(assistant_message)

        for tool_call in assistant_message.tool_calls:
            result = run_tool(tool_call)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result)
            })

    return "[Stopped: too many tool rounds]"


# ---------------------------------------------------------
# 6. CHAT LOOP - USER TYPES PROMPTS
# ---------------------------------------------------------

messages = [
    {
        "role": "system",
        "content": (
            "You are a helpful assistant. You have tools for calculating "
            "factorials and for getting the current weather in Prague. "
            "Use a tool only when the question needs it; otherwise answer directly."
        )
    }
]

print("Chat with the LLM. Type 'exit' to quit.")

while True:
    user_input = input("\nYou: ").strip()

    if user_input.lower() in ("exit", "quit"):
        print("Bye!")
        break

    if not user_input:
        continue

    messages.append({"role": "user", "content": user_input})

    answer = ask_llm(messages)

    print("\n[FINAL ANSWER]")
    print(answer)