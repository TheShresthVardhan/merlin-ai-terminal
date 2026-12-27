import os
import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from google import genai
from google.genai import types

# 1. Load API key and create client
load_dotenv()
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# ==========================================
# MODEL ROUTING
# ==========================================
PRO_MODEL = "gemini-2.5-pro"
FLASH_MODEL = "gemini-2.5-flash"

def get_model_for_prompt(prompt):
    # Tier 2: The "Heavy" Assets (Pro)
    # Only deploy these if the user explicitly asks for database interaction
    if any(keyword in prompt.lower() for keyword in ["database", "sql", "query", "table", "delete"]):
        return PRO_MODEL

    # Tier 1: The "Fast" Assets (Flash)
    # Default to the ultra-fast Flash model for everything else
    return FLASH_MODEL

def get_speaker_label(model):
    return "Merlin Jr." if model == FLASH_MODEL else "Merlin"

# ==========================================
# RATE LIMIT RESET CALCULATOR
# ==========================================
def get_daily_reset_message():
    """
    Google's free-tier daily quotas (RPD) reset at midnight Pacific Time.
    Calculates the next reset moment and shows it in the user's local
    system timezone, so anyone running this script gets an accurate
    "try again at ___" message regardless of where they are.
    """
    pacific_now = datetime.now(ZoneInfo("America/Los_Angeles"))
    next_reset_pacific = (pacific_now + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    local_reset = next_reset_pacific.astimezone()
    local_tz_name = local_reset.tzname()

    return (
        f"You've likely hit Google's free-tier DAILY quota (not just a per-minute limit). "
        f"This resets at midnight Pacific Time, which is approximately "
        f"{local_reset.strftime('%I:%M %p')} {local_tz_name} on "
        f"{local_reset.strftime('%B %d')} in your local time. "
        f"Try again after that."
    )

# ==========================================
# THE TOOL & GUARDRAIL
# ==========================================
def validate_and_execute_sql(query: str):
    if not isinstance(query, str) or not query.strip():
        return "Error: No SQL query provided."

    clean_query = query.replace("```sql", "").replace("```", "").strip().upper()
    denylist = ["DROP", "DELETE", "TRUNCATE", "ALTER"]

    for word in denylist:
        if word in clean_query:
            print(f"\n🚨 [GUARDRAIL TRIGGERED] Blocked destructive keyword: {word}")
            return f"Error: System blocked the query. You are not authorized to use {word}."

    print(f"\n✅ [DATABASE EXECUTING]: {query}")
    return "Query successful: [Mock Data Returned]"

# New SDK's function-calling tool schema
sql_function = types.FunctionDeclaration(
    name="validate_and_execute_sql",
    description="Executes a SQL query on the database.",
    parameters=types.Schema(
        type="OBJECT",
        properties={
            "query": types.Schema(
                type="STRING",
                description="The exact SQL query to execute."
            )
        },
        required=["query"]
    )
)
sql_tool = types.Tool(function_declarations=[sql_function])

SYSTEM_PROMPT = (
    "You are Merlin, a secure AI assistant developed by Shresth Vardhan. "
    "If asked about your creator, origin, or ownership, you must explicitly state: "
    "'I was developed by Shresth Vardhan.' You have no other affiliations. "
    "Use your tools to run database queries if asked."
)

# Free-tier Gemini 2.5 Flash allows 5 requests per minute (RPM).
# 60s / 5 = 12s minimum spacing; we add a small safety margin.
MIN_SECONDS_BETWEEN_REQUESTS = 13

# Safety cap so a model stuck calling tools can't loop forever.
MAX_TOOL_ROUNDS = 10

# ==========================================
# THE INTERACTIVE LOOP
# ==========================================
print("==================================================")
print("🛡️ AI Terminal Initialized (Owner - Shresth Vardhan)")
print("Project Merlin: Manners maketh man. Guardrails maketh machine.")
print("Type your prompt below. Type 'exit' or 'quit' to close.")
print("==================================================")

last_model = None
chat_history = []  # List of types.Content objects, carried across turns

while True:
    user_prompt = input("\nYou: ")

    if user_prompt.lower() in ['exit', 'quit']:
        print("Shutting down terminal...")
        break

    selected_model_name = get_model_for_prompt(user_prompt)

    if last_model == PRO_MODEL and selected_model_name == FLASH_MODEL:
        print("\n🔄 Transferring to Merlin Jr.")

    speaker_label = get_speaker_label(selected_model_name)

    try:
        chat = client.chats.create(
            model=selected_model_name,
            history=chat_history,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=[sql_tool]
            )
        )

        response = chat.send_message(user_prompt)

        # Handle one or more function calls, including chained tool calls.
        # Every function_call in a response must get a matching function_response.
        tool_rounds = 0
        while response.function_calls:
            tool_rounds += 1
            if tool_rounds > MAX_TOOL_ROUNDS:
                # Raise without saving history so the last good conversation state is kept.
                raise RuntimeError(
                    f"Tool-call loop exceeded {MAX_TOOL_ROUNDS} rounds; aborting this turn."
                )

            response_parts = []

            for call in response.function_calls:
                if call.name == "validate_and_execute_sql":
                    query_arg = (call.args or {}).get("query") or ""
                    tool_result = validate_and_execute_sql(query_arg)
                    response_parts.append(
                        types.Part.from_function_response(
                            name=call.name,
                            response={"result": tool_result}
                        )
                    )
                else:
                    response_parts.append(
                        types.Part.from_function_response(
                            name=call.name,
                            response={"error": f"Unknown tool: {call.name}"}
                        )
                    )

            response = chat.send_message(response_parts)

        ai_reply = response.text or "[No text response returned]"
        print(f"\n{speaker_label}: {ai_reply}")

        chat_history = chat.get_history()
        last_model = selected_model_name

        # Pace requests to stay under the free-tier per-minute limit.
        # Placed here (after a successful reply) so the FIRST message of
        # the session isn't delayed, and failed calls don't add extra wait.
        time.sleep(MIN_SECONDS_BETWEEN_REQUESTS)

    except Exception as e:
        error_text = str(e)

        if "429" in error_text or "quota" in error_text.lower() or "resourceexhausted" in error_text.lower():
            match = re.search(r'retry in ([0-9.]+)s', error_text, re.IGNORECASE)

            if match:
                wait_time = float(match.group(1))
                print(f"\n⏳ [RATE LIMIT REACHED] Please wait {wait_time:.1f} seconds before sending another message.")
            else:
                print(f"\n⏳ [RATE LIMIT REACHED] {get_daily_reset_message()}")
        else:
            print(f"\n❌ [SYSTEM ERROR] {error_text}")