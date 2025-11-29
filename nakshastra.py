import requests
import json
import os
import sys
from dotenv import load_dotenv
from groq import Groq

# 1. LOAD ENVIRONMENT VARIABLES
load_dotenv()

# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------
ASTRO_API_KEY = os.getenv('astronomy_api_key') 
GROQ_API_KEY = os.getenv('groq_api_key')
GROQ_MODEL = "openai/gpt-oss-20b" 

client = Groq(api_key=GROQ_API_KEY)

# ---------------------------------------------------------
# 2. HELPER: LOAD JSON FILES
# ---------------------------------------------------------
def load_json_file(filename):
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: File '{filename}' not found.")
        return None
    except json.JSONDecodeError:
        print(f"❌ Error: File '{filename}' is not valid JSON.")
        return None

# ---------------------------------------------------------
# 3. HELPER: SAVE MARKDOWN FILE
# ---------------------------------------------------------
def save_markdown_file(filename, content):
    try:
        # Sanitize filename (remove spaces/special chars)
        clean_filename = "".join([c for c in filename if c.isalnum() or c in (' ', '.', '_')]).replace(" ", "_")
        
        with open(clean_filename, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"\n💾 Report successfully saved to: {clean_filename}")
        return True
    except Exception as e:
        print(f"❌ Error saving file: {e}")
        return False

# ---------------------------------------------------------
# 4. CALL ASTROLOGY API
# ---------------------------------------------------------
def get_moon_details(input_data):
    url = "https://json.freeastrologyapi.com/planets/extended"
    
    payload = {
        "year": input_data.get("year"),
        "month": input_data.get("month"),
        "date": input_data.get("date"),
        "hours": input_data.get("hours"),
        "minutes": input_data.get("minutes"),
        "seconds": input_data.get("seconds", 0),
        "latitude": input_data.get("latitude"),
        "longitude": input_data.get("longitude"),
        "timezone": input_data.get("timezone"),
        "config": input_data.get("config", {
            "observation_point": "topocentric", 
            "ayanamsha": "lahiri"
        })
    }

    headers = {
        'Content-Type': 'application/json', 
        'x-api-key': ASTRO_API_KEY
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code in [401, 403]:
            print("❌ Error: Invalid Astrology API Key or Forbidden access.")
            return None
            
        response.raise_for_status()
        data = response.json()
        
        if "output" in data and "Moon" in data["output"]:
            return data["output"]["Moon"]
        else:
            print("❌ API Error: Response did not contain 'output' or 'Moon' data.")
            return None

    except Exception as e:
        print(f"❌ Network/API Error: {e}")
        return None

# ---------------------------------------------------------
# 5. RETRIEVE TEXT FROM DB
# ---------------------------------------------------------
def get_nakshatra_text(moon_data, nakshatra_db):
    nak_name = moon_data.get('nakshatra') or moon_data.get('nakshatra_name')
    nak_pada = moon_data.get('nakshatra_pada') or moon_data.get('nakshatra_pad')

    if not nak_name or not nak_pada:
        print("❌ Error: Could not extract Nakshatra Name/Pada from API.")
        return None, None

    nak_pada = str(nak_pada)

    print(f"   ✓ Detected: {nak_name} (Pada {nak_pada})")

    if nak_name in nakshatra_db:
        description = nakshatra_db[nak_name].get("description", "")
        padas_dict = nakshatra_db[nak_name].get("padas", {})
        pada_text = padas_dict.get(nak_pada, "")
        
        if not pada_text:
            print(f"   ⚠️ Warning: Specific text for Pada {nak_pada} missing.")
            
        return description, pada_text
    else:
        print(f"❌ Error: Nakshatra '{nak_name}' not found in 'nakshatra_data.json'.")
        return None, None

# ---------------------------------------------------------
# 6. GENERATE REPORT (GROQ)
# ---------------------------------------------------------
def generate_report(user_name, user_gender, nakshatra, pada, context_text):
    prompt = f"""
    Act as an expert Vedic Astrologer. Write a personalized assessment report.

    **Client Details:**
    - Name: {user_name}
    - Gender: {user_gender}
    - Placement: Moon in {nakshatra} Nakshatra, Pada {pada}

    **Astrological Reading (Source of Truth):**
    "{context_text}"

    **Formatting Instructions:**
    - The output MUST be in **Markdown**.
    - Use `#` for the Main Title (e.g., # Astrology Report for {user_name}).
    - Use `##` for Section Headers (e.g., ## Core Personality).
    - Use bullet points `- ` for lists.
    - Use **bold** text for key strengths or warnings.
    - Do not wrap the output in a code block (like ```markdown). Just return the raw markdown.

    **Content Structure:**
    1. **Introduction**: Welcoming the user and mentioning their star.
    2. **The Essence**: Analyzing their nature based on the source text.
    3. **Strengths & Superpowers**: Bullet points of positive traits.
    4. **Challenges & Growth**: Areas to watch out for.
    5. **Cosmic Guidance**: A final empowering thought.
    """

    try:
        chat = client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a professional Vedic Astrologer."},
                {"role": "user", "content": prompt}
            ],
            model=GROQ_MODEL,
            temperature=0.7
        )
        return chat.choices[0].message.content
    except Exception as e:
        return f"❌ AI Generation Error: {e}"

# ---------------------------------------------------------
# MAIN EXECUTION
# ---------------------------------------------------------
def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding='utf-8')

    print("\n--- 🔮 Starting Astrology Assessment ---")
    
    # 1. Load Data
    user_data = load_json_file("nakshastra_user_data.json")
    db_data = load_json_file("nakshatra_data.json")
    
    if not user_data or not db_data: return

    # 2. Call API
    print("📡 Calling Astrology API...")
    moon_data = get_moon_details(user_data)
    if not moon_data: return

    # 3. Get Text
    print("📖 Retrieving Interpretations...")
    intro, details = get_nakshatra_text(moon_data, db_data)
    if not details: print("❌ Error: Could not retrieve Nakshatra text."); return

    #print(intro,details)

    # 4. Generate Report
    print("🤖 Generating Markdown Report...")
    
    user_name = user_data.get("name", "User")
    nak_name = moon_data.get('nakshatra') or moon_data.get('nakshatra_name')
    nak_pada = moon_data.get('nakshatra_pada') or moon_data.get('nakshatra_pad')
    
    full_context = f"Overview: {intro}\n\nSpecific Prediction: {details}"
    
    report_content = generate_report(
        user_name=user_name,
        user_gender=user_data.get("gender", "Neutral"),
        nakshatra=nak_name,
        pada=nak_pada,
        context_text=full_context
    )

    # 5. Save to File
    filename = f"{user_name}_Assessment.md"
    save_markdown_file(filename, report_content)

    print("\n" + "="*60)
    print(f"Done! Open '{filename}' to see the formatted report.")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()