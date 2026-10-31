# Ověřeno s gemma 4 Q4 na llama cpp
# Vrátí factorial


import json

import math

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

    }

]

 

 

# ---------------------------------------------------------

# 4. USER QUESTION

# ---------------------------------------------------------

 

messages = [

    {

        "role": "user",

        "content": "What is the factorial of 20?"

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