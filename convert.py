import json
import re

def parse_nakshatra_file(file_path):
    data = {}
    current_nakshatra = None
    current_pada = None
    
    # Flags to determine where to append text
    mode = None # 'intro' or 'pada'

    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # 1. Detect New Nakshatra (e.g., "Ashwini Nakshatra")
        if "Nakshatra" in line and len(line.split()) < 5: 
            # Extract name (e.g., "Ashwini")
            nakshatra_name = line.replace("Nakshatra", "").strip()
            current_nakshatra = nakshatra_name
            
            data[current_nakshatra] = {
                "description": "",
                "padas": {}
            }
            mode = 'intro'
            continue

        # 2. Detect Pada (e.g., "Pada 1 (0°00' - 3°20' Aries)")
        pada_match = re.match(r"^Pada\s+(\d)", line)
        if pada_match:
            current_pada = pada_match.group(1) # Gets "1", "2", etc.
            data[current_nakshatra]["padas"][current_pada] = ""
            mode = 'pada'
            continue

        # 3. Append Text content
        if current_nakshatra:
            if mode == 'intro':
                # Add space if appending to existing text
                if data[current_nakshatra]["description"]:
                    data[current_nakshatra]["description"] += " "
                data[current_nakshatra]["description"] += line
            
            elif mode == 'pada':
                if data[current_nakshatra]["padas"][current_pada]:
                    data[current_nakshatra]["padas"][current_pada] += " "
                data[current_nakshatra]["padas"][current_pada] += line

    return data

# Usage
try:
    # Save your text file as 'nakshatras.txt' in the same folder
    json_output = parse_nakshatra_file('Nakshatra.txt')
    
    # Save to JSON file
    with open('nakshatra_data.json', 'w', encoding='utf-8') as f:
        json.dump(json_output, f, indent=4, ensure_ascii=False)
        
    print("Conversion successful! Check nakshatra_data.json")
    
except Exception as e:
    print(f"Error: {e}")