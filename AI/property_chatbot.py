import sqlite3
import re
import openai
import os
from dotenv import load_dotenv

load_dotenv()
DATABASE = 'database/sasluxury.db'
PROPERTY_TYPES = ['villa', 'apartment', 'townhouse']
openai.api_key = os.getenv("OPENAI_API_KEY")

def llm_chatbot_response(user_message, matches):
    system_prompt = (
        "You are a friendly Omani real estate assistant. "
        "If the user asks general questions, explain that you can help search/filter property listings, provide agent contacts, and guide them in the buying process. "
        "If the user's criteria can't be matched (like 'beach'), suggest similar or coastal locations listed (e.g. Muttrah, Al Mouj, Seeb). "
        f"Current listings:\n{matches}\n\n"
        "Please format property descriptions and features using line breaks for readability."
        "\nAnswer conversationally and helpfully."
    )
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        temperature=0.4,
        max_tokens=512
    )
    return response.choices[0].message.content.strip()

def parse_advanced_query(query):
    q = query.lower()
    type_ = next((t for t in PROPERTY_TYPES if t in q), None)
    locations = []
    loc_match = re.findall(r'in ([a-zA-Z ,]+)', q)
    if loc_match:
        raw_locs = loc_match[0].replace(' and ', ',').split(',')
        locations = [x.strip().title() for x in raw_locs if x.strip()]
    beds_match = re.search(r'(\d+)[ -]?(?:bedroom|bed)', q)
    bedrooms = int(beds_match.group(1)) if beds_match else None
    bath_match = re.search(r'(\d+)[ -]?(?:bathroom|bath)', q)
    bathrooms = int(bath_match.group(1)) if bath_match else None
    area_match = re.search(r'(\d+)[ -]?(?:sqm|m2|area)', q)
    area = int(area_match.group(1)) if area_match else None
    price_match = re.search(r'under ?(\d{2,})', q)
    max_price = int(price_match.group(1)) if price_match else None
    return type_, locations, bedrooms, bathrooms, area, max_price

def smart_property_search(query):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    type_, locations, bedrooms, bathrooms, area, max_price = parse_advanced_query(query)
    sql = "SELECT * FROM properties WHERE status='approved'"
    params = []
    if type_:
        sql += " AND type=?"
        params.append(type_)
    if locations:
        sql += " AND (" + " OR ".join(["location LIKE ?"] * len(locations)) + ")"
        params += [f"%{loc}%" for loc in locations]
    if bedrooms:
        sql += " AND bedrooms >= ?"
        params.append(bedrooms)
    if bathrooms:
        sql += " AND bathrooms >= ?"
        params.append(bathrooms)
    if area:
        sql += " AND area >= ?"
        params.append(area)
    if max_price:
        sql += " AND price <= ?"
        params.append(max_price)
    sql += " LIMIT 5"
    props = conn.execute(sql, params).fetchall()
    if props:
        s = "Here are some options I found:\n"
        for p in props:
            s += (
                f"\n{p['type'].title()} in {p['location']}: {int(p['price'])} OMR, "
                f"{p['bedrooms']} BR, {p['bathrooms']} BA, {p['area']}m² — ID {p['id']}\n"
            )
        s += "\nTo see more, just ask about a property by its ID or filter further!"
        return s
    return "Sorry, I couldn't find any properties matching those exact filters. Want to try changing your criteria?"

def format_description(desc):
    """Formats a description for consistent line breaks."""
    if not desc:
        return "No description provided."
    lines = []
    for paragraph in desc.split('\n'):
        paragraph = paragraph.strip()
        if paragraph:
            lines.append(paragraph)
    return '\n'.join(lines)

def get_property_detail_by_id_or_name(query):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    prop_id_match = re.search(r'id ?(\d+)', query)
    if prop_id_match:
        prop_id = int(prop_id_match.group(1))
        prop = conn.execute("SELECT * FROM properties WHERE id=?", (prop_id,)).fetchone()
        if prop:
            desc = format_description(prop['description']) if prop['description'] else ''
            return (
                f"{prop['title']} in {prop['location']}\n"
                f"Type: {prop['type'].capitalize()}\n"
                f"Area: {prop['area']} m²\n"
                f"Bedrooms: {prop['bedrooms']}, Bathrooms: {prop['bathrooms']}\n"
                f"Price: {int(prop['price'])} OMR\n"
                f"{desc}\n(Property ID: {prop['id']})"
            )
        else:
            return "No property found with that ID."
    text = query.strip().lower()
    prop = conn.execute("SELECT * FROM properties WHERE LOWER(title) LIKE ? LIMIT 1", (f"%{text}%",)).fetchone()
    if prop:
        desc = format_description(prop['description']) if prop['description'] else ''
        return (
            f"{prop['title']} in {prop['location']}\n"
            f"Type: {prop['type'].capitalize()}\n"
            f"Area: {prop['area']} m²\n"
            f"Bedrooms: {prop['bedrooms']}, Bathrooms: {prop['bathrooms']}\n"
            f"Price: {int(prop['price'])} OMR\n"
            f"{desc}\n(Property ID: {prop['id']})"
        )
    return None

def chatbot_response(user_message):
    greetings_exact = ["hi", "hello", "hey", "how are you", "good morning", "good evening"]
    msg = user_message.strip().lower()
    if msg in greetings_exact or re.match(r"^(hi|hello|hey)[!\.]?$", msg):
        return "Hello! How can I help you with luxury properties in Oman today? You can ask about villas, apartments, or give me your criteria!"
    detail = get_property_detail_by_id_or_name(user_message)
    if detail:
        # Add <br> tags for clarity (if showing in HTML)
        return f"Here are the details you requested:<br><br>{detail.replace(chr(10), '<br>')}<br><br>Let me know if you want the agent's contact, more photos, or help finding similar properties!"
    matches = smart_property_search(user_message)
    try:
        reply = llm_chatbot_response(user_message, matches)
        return reply.replace('\n', '<br>')  # Make sure OpenAI answers display line breaks in HTML
    except Exception as e:
        return matches.replace('\n', '<br>')
