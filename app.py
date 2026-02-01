from flask import Flask, render_template, request, jsonify, redirect, url_for
from flatlib.datetime import Datetime
from flatlib.geopos import GeoPos
from flatlib.chart import Chart
from flatlib import const
from geopy.geocoders import Nominatim
import random
import swisseph as swe
import google.generativeai as genai
import os

# Configure Gemini API
# In production, use os.environ.get('GEMINI_API_KEY')
GEMINI_KEY = "AIzaSyC3pT5gl3BDJIGj3yLQRHMLcm6FvOA8WH4" 
genai.configure(api_key=GEMINI_KEY)

# Find a valid model
try:
    available_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
    print(f"AVAILABLE MODELS: {available_models}")
    
    # Prefer gemini-pro or flash if available, else pick first
    if 'models/gemini-1.5-flash' in available_models:
        model_name = 'gemini-1.5-flash'
    elif 'models/gemini-pro' in available_models:
        model_name = 'gemini-pro'
    elif available_models:
        model_name = available_models[0].replace('models/', '') # Strip prefix if needed for instantiation
    else:
        model_name = 'gemini-pro' # Fallback
        
    print(f"USING MODEL: {model_name}")
    model = genai.GenerativeModel(model_name)
    
except Exception as e:
    print(f"Error listing models: {e}")
    model = genai.GenerativeModel('gemini-pro')

app = Flask(__name__)

# Initialize Geocoder
geolocator = Nominatim(user_agent="kundli_app")

# Sign Map for convenience
SIGN_MAP = {
    'Aries': 1, 'Taurus': 2, 'Gemini': 3, 'Cancer': 4,
    'Leo': 5, 'Virgo': 6, 'Libra': 7, 'Scorpio': 8,
    'Sagittarius': 9, 'Capricorn': 10, 'Aquarius': 11, 'Pisces': 12
}

# Sign Names for Reverse Mapping
SIGN_NAMES = {v: k for k, v in SIGN_MAP.items()}

# Translation Data
TRANSLATIONS = {
    'en': {
        'title': 'Kundli Maker',
        'subtitle': 'Powered by AI',
        'home_title': 'FREE KUNDLI MAKING SOFTWARE',
        'home_desc': 'Generate your precise Vedic Birth Chart with Kundli Maker. Discover planetary positions, doshas, and predictions instantly.',
        'form_header': 'Enter Birth Details',
        'name': 'Name',
        'email': 'Email',
        'date': 'Birth Date',
        'time': 'Birth Time',
        'place': 'Birth Place',
        'get_kundli': 'Get Kundli',
        'clear': 'Clear',
        'talk_astro': 'Talk To Astrologer',
        'chat_astro': 'Chat With Astrologer',
        'report_title': 'YOUR PERSONALIZED JANAM KUNDLI REPORT',
        'lagna_chart': 'Lagna Chart (Birth Chart)',
        'navamsa_chart': 'Navamsa Chart (D9)',
        'planetary_pos': 'Planetary Position',
        'dasha_head': 'Vimshottari Dasha (Mahadasha)',
        'predictions': 'House Predictions',
        'planet': 'Planet',
        'sign': 'Sign',
        'degree': 'Degree',
        'start': 'Start',
        'end': 'End',
        'nav_home': 'Home',
        'nav_astro': 'Astrologer Online',
        'nav_panchang': 'Panchang',
        'nav_muhurat': 'Muhurat', 
        'nav_match': 'Matchmaking',
        'nav_feed': 'Astrology Feed',
        'nav_shop': 'Astro Shop',
        'footer_copy': '2024 Kundli Maker. All rights reserved.',
        'dosha_report': 'Dosha Analysis',
        'mangal_dosh': 'Mangal Dosha',
        'kaal_sarp': 'Kaal Sarp Dosha',
        'status': 'Status',
        'present': 'Present',
        'absent': 'Absent',
        'type': 'Type',
        'reason': 'Reason',
        'high': 'High',
        'low': 'Low'
    },
    'hi': {
        'title': 'कुंडली मेकर',
        'subtitle': 'AI द्वारा संचालित',
        'home_title': 'मुफ्त कुंडली निर्माण सॉफ्टवेयर',
        'home_desc': 'कुंडली मेकर के साथ अपनी सटीक वैदिक जन्म कुंडली बनाएं। ग्रह स्थिति, दोष और भविष्यवाणियां तुरंत जानें।',
        'form_header': 'जन्म विवरण दर्ज करें',
        'name': 'नाम',
        'email': 'ईमेल',
        'date': 'जन्म तिथि',
        'time': 'जन्म समय',
        'place': 'जन्म स्थान',
        'get_kundli': 'कुंडली देखें',
        'clear': 'साफ़ करें',
        'talk_astro': 'ज्योतिषी से बात करें',
        'chat_astro': 'ज्योतिषी से चैट करें',
        'report_title': 'आपकी विस्तृत जन्म कुंडली रिपोर्ट',
        'lagna_chart': 'लग्न कुंडली (जन्म कुंडली)',
        'navamsa_chart': 'नवमांश कुंडली (D9)',
        'planetary_pos': 'ग्रह स्थिति',
        'dasha_head': 'विंशोत्तरी दशा (महादशा)',
        'predictions': 'भाव फल',
        'planet': 'ग्रह',
        'sign': 'राशि',
        'degree': 'अंश',
        'start': 'आरंभ',
        'end': 'समाप्त',
        'nav_home': 'होम',
        'nav_astro': 'ज्योतिषी ऑनलाइन',
        'nav_panchang': 'पंचांग',
        'nav_muhurat': 'मुहूर्त',
        'nav_match': 'कुंडली मिलान',
        'nav_feed': 'ज्योतिष फीड',
        'nav_shop': 'एस्ट्रो शॉप',
        'footer_copy': '2024 कुंडली मेकर। सर्वाधिकार सुरक्षित।',
        'dosha_report': 'दोष विश्लेषण',
        'mangal_dosh': 'मंगल दोष',
        'kaal_sarp': 'काल सर्प दोष',
        'status': 'स्थिति',
        'present': 'उपस्थित',
        'absent': 'अनुपस्थित',
        'type': 'प्रकार',
        'reason': 'कारण',
        'high': 'उच्च',
        'low': 'आंशिक'
    }
}

PLANET_NAMES_HI = {
    'Sun': 'सूर्य', 'Moon': 'चंद्र', 'Mars': 'मंगल', 'Mercury': 'बुध',
    'Jupiter': 'गुरु', 'Venus': 'शुक्र', 'Saturn': 'शनि', 'Rahu': 'राहु', 'Ketu': 'केतु', 'Ascendant': 'लग्न'
}

SIGN_NAMES_HI = {
    'Aries': 'मेष', 'Taurus': 'वर्षभ', 'Gemini': 'मिथुन', 'Cancer': 'कर्क',
    'Leo': 'सिंह', 'Virgo': 'कन्या', 'Libra': 'तुला', 'Scorpio': 'वृश्चिक',
    'Sagittarius': 'धनु', 'Capricorn': 'मकर', 'Aquarius': 'कुंभ', 'Pisces': 'मीन'
}

def get_lat_lon(city_name):
    """
    Get latitude and longitude for a given city name.
    """
    try:
        location = geolocator.geocode(city_name)
        if location:
            return location.latitude, location.longitude
        return None, None
    except Exception as e:
        print(f"Error fetching location: {e}")
        return None, None

def get_sidereal_pos(tropical_lon, ayanamsa):
    """
    Convert Tropical Longitude to Sidereal.
    """
    return (tropical_lon - ayanamsa) % 360

def get_sign_from_lon(lon, lang='en'):
    """
    Get Sign Name and Degree from absolute longitude.
    """
    sign_idx = int(lon // 30) + 1
    degree = lon % 30
    name = SIGN_NAMES.get(sign_idx, "Aries")
    if lang == 'hi':
        name = SIGN_NAMES_HI.get(name, name)
    return name, sign_idx, degree

@app.route('/')
def home():
    """
    Page 1: Input Form Only
    """
    lang = request.args.get('lang', 'en')
    texts = TRANSLATIONS.get(lang, TRANSLATIONS['en'])
    return render_template('index.html', texts=texts, lang=lang)

@app.route('/report', methods=['GET', 'POST'])
def report():
    if request.method == 'GET':
        return redirect(url_for('home'))
    """
    Page 2: The Result Dashboard
    """
    data = None
    error = None
    
    # Language from query or form? Form submission, so maybe hidden input or default
    # For now let's assume english unless explicitly handled, but we need to pass lang through
    # Let's check a hidden field or query arg
    # Since it's a POST, we should check form data
    lang = request.form.get('lang', 'en')
    texts = TRANSLATIONS.get(lang, TRANSLATIONS['en'])
    
    try:
        # 1. Get data from the form
        name = request.form.get('name')
        email = request.form.get('email')
        city = request.form.get('city')
        # Date parts
        date_day = request.form.get('day')
        date_month = request.form.get('month')
        date_year = request.form.get('year')
        
        # Time parts
        t_hour = request.form.get('hour')
        t_minute = request.form.get('minute')
        t_ampm = request.form.get('ampm')
        
        # Convert 12H to 24H
        h = int(t_hour)
        if t_ampm == 'PM' and h != 12:
            h += 12
        elif t_ampm == 'AM' and h == 12:
            h = 0
        time = f"{h:02d}:{t_minute}" 
        
        # Format correction: Construct YYYY/MM/DD
        date = f"{date_year}/{date_month}/{date_day}" 
        
        # 2. Setup Location
        lat, lon = get_lat_lon(city)
        
        if lat is None or lon is None:
            return render_template('index.html', error=f"Could not find city: '{city}'")
        else:
            # 3. Calculate Chart (TROPICAL FIRST)
            date_obj = Datetime(date, time, '+05:30') 
            geo_loc = GeoPos(lat, lon) 
            chart = Chart(date_obj, geo_loc)
            
            # 4. Get Ayanamsa (Lahiri)
            # flatlib stores JD, but we need UT. flatlib.datetime.jd is UT?
            # Let's assume standard JD.
            jd = date_obj.jd
            swe.set_sid_mode(swe.SIDM_LAHIRI)
            ayanamsa = swe.get_ayanamsa_ut(jd)
            
            # Objects to track
            objects = [
                const.SUN, const.MOON, const.MARS, const.MERCURY, 
                const.JUPITER, const.VENUS, const.SATURN, const.NORTH_NODE, const.SOUTH_NODE, const.ASC
            ]
            
            planet_data = []
            house_data = {i: {'sign': 0, 'planets': []} for i in range(1, 13)}
            
            # --- PROCESS ASCENDANT FIRST ---
            asc = chart.get(const.ASC)
            # Adjust to Vedic
            asc_vedic_lon = get_sidereal_pos(asc.lon, ayanamsa)
            asc_sign_name, asc_sign_num, asc_deg = get_sign_from_lon(asc_vedic_lon)
            
            # --- CALCULATE HOUSES (Whole Sign) ---
            for h in range(1, 13):
                sign_num = (asc_sign_num + h - 1 - 1) % 12 + 1
                house_data[h]['sign'] = sign_num

            # --- D9 CONFIG (NAVAMSA) ---
            d9_house_data = {i: {'sign': 0, 'planets': []} for i in range(1, 13)}
            
            def get_d9_sign(lon, sign_num):
                # Each pada is 3 deg 20 min = 3.333333 deg
                # Relative pos in sign
                rel_deg = lon % 30
                pada = int(rel_deg // 3.333333333) + 1 # 1 to 9
                
                # Rule:
                # Fire (1,5,9) start Aries(1)
                # Earth (2,6,10) start Cap(10)
                # Air (3,7,11) start Lib(7)
                # Water (4,8,12) start Can(4)
                
                start_sign = 0
                if sign_num in [1, 5, 9]: start_sign = 1
                elif sign_num in [2, 6, 10]: start_sign = 10
                elif sign_num in [3, 7, 11]: start_sign = 7
                elif sign_num in [4, 8, 12]: start_sign = 4
                
                d9_sign = (start_sign + pada - 1 - 1) % 12 + 1
                return d9_sign

            # Ascendant D9
            asc_d9_sign = get_d9_sign(asc_vedic_lon, asc_sign_num)
            for h in range(1, 13):
                # D9 Chart is also drawn as a Rashi chart (Whole Sign from D9 Asc)
                sign_num = (asc_d9_sign + h - 1 - 1) % 12 + 1
                d9_house_data[h]['sign'] = sign_num

            # --- VIMSHOTTARI DASHA FULL CALCULATION ---
            # Order: Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury
            # Years: 7, 20, 6, 10, 7, 18, 16, 19, 17
            
            dasha_chart = []
            
            # --- PROCESS PLANETS ---
            moon_vedic_lon = 0
            # --- PROCESS PLANETS ---
            moon_vedic_lon = 0
            # Data containers for Dosha Calc
            planet_details = {} # {id: {'lon': deg, 'house': num}}

            for obj_id in objects:
                # Use Ascendant calculated above
                if obj_id == const.ASC:
                    sign_name = asc_sign_name 
                    sign_num = asc_sign_num
                    display_name = "Ascendant"
                    if lang == 'hi': display_name = PLANET_NAMES_HI.get('Ascendant', 'Lagna')
                    vedic_lon = asc_vedic_lon
                    # Ascendant doesn't have a 'house' in the same way, technically House 1.
                else:
                    obj = chart.get(obj_id)
                    # Convert to Vedic
                    vedic_lon = get_sidereal_pos(obj.lon, ayanamsa)
                    sign_name, sign_num, degree = get_sign_from_lon(vedic_lon, lang)
                    
                    display_name = obj_id
                    if obj_id == const.NORTH_NODE: display_name = "Rahu"
                    if obj_id == const.SOUTH_NODE: display_name = "Ketu"
                    
                    if lang == 'hi':
                        display_name = PLANET_NAMES_HI.get(display_name, display_name)

                    # Capture Moon for Dasha
                    if obj_id == const.MOON:
                        moon_vedic_lon = vedic_lon

                # Add to Table
                planet_data.append({
                    "name": display_name,
                    "sign": sign_name,
                    "sign_num": sign_num,
                    "degree": f"{degree:.2f}"
                })
                
                # --- Map to D1 House ---
                if obj_id != const.ASC: 
                    house_num = (sign_num - asc_sign_num + 12) % 12 + 1
                    
                    # Store for Dosha Calc using ID as key (Robust)
                    planet_details[obj_id] = {'lon': vedic_lon, 'house': house_num}

                    # Short name for Chart
                    short_name = display_name[:2].upper()
                    if lang == 'hi':
                        short_name = display_name[:1] # First char for Hindi (Su, Mo etc -> S, C etc)
                    
                    house_data[house_num]['planets'].append(short_name)

                # --- Map to D9 House ---
                # Calculate D9 Sign for this planet
                p_d9_sign = get_d9_sign(vedic_lon, sign_num)
                # Map to House relative to D9 Ascendant
                if obj_id != const.ASC:
                    d9_house_num = (p_d9_sign - asc_d9_sign + 12) % 12 + 1
                    short_name = display_name[:2].upper()
                    if lang == 'hi': short_name = display_name[:1]
                    d9_house_data[d9_house_num]['planets'].append(short_name)

            # --- VIMSHOTTARI DASHA FULL CALCULATION ---
            # Order: Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury
            # Years: 7, 20, 6, 10, 7, 18, 16, 19, 17
            
            dasha_chart = []
            
            # 1. Calc Nakshatra details
            nak_span = 13.333333333
            nak_pos_total = moon_vedic_lon / nak_span # 0.0 to 26.99
            nak_index = int(nak_pos_total) # 0 to 26
            fraction_passed = nak_pos_total - nak_index
            fraction_remaining = 1.0 - fraction_passed
            
            # 2. Cycle Definitions
            lords = ['Ketu', 'Venus', 'Sun', 'Moon', 'Mars', 'Rahu', 'Jupiter', 'Saturn', 'Mercury']
            years = [7, 20, 6, 10, 7, 18, 16, 19, 17]
            
            # Map Nakshatra (0-26) to Lord Index (0-8)
            # Ashwini(0) -> Ketu(0), Bharani(1) -> Venus(1)...
            start_lord_idx = nak_index % 9
            
            # 3. Calculate Balance of Dasha (First Period)
            balance_years = years[start_lord_idx] * fraction_remaining
            
            # Start Date
            birth_date = date_obj # datetime object from flatlib
            # We need to manually add years/days. Let's use simple logic or python datetime
            import datetime
            # flatlib Date is actually a specific object, let's convert to python datetime
            # input 'date' (str), 'time' (str)
            # input 'date' (str) is 'YYYY/MM/DD', 'time' (str) is 'HH:MM'
            try:
                curr_date = datetime.datetime.strptime(f"{date} {time}", "%Y/%m/%d %H:%M")
            except:
                curr_date = datetime.datetime.now()

            # First Lord
            lord_name = lords[start_lord_idx]
            if lang == 'hi': lord_name = PLANET_NAMES_HI.get(lord_name, lord_name)
            
            first_end_date = curr_date + datetime.timedelta(days=balance_years * 365.25)
            dasha_chart.append({
                "lord": lord_name,
                "start": curr_date.strftime("%d-%m-%Y"),
                "end": first_end_date.strftime("%d-%m-%Y"),
                "duration": f"{balance_years:.1f} Yrs (Bal)"
            })
            
            curr_date = first_end_date
            
            # Next Lords (Run for 120 years basically)
            for i in range(1, 10):
                idx = (start_lord_idx + i) % 9
                duration = years[idx]
                end_date = curr_date + datetime.timedelta(days=duration * 365.25)
                
                lord_name = lords[idx]
                if lang == 'hi': lord_name = PLANET_NAMES_HI.get(lord_name, lord_name)
                
                dasha_chart.append({
                    "lord": lord_name,
                    "start": curr_date.strftime("%d-%m-%Y"),
                    "end": end_date.strftime("%d-%m-%Y"),
                    "duration": f"{duration} Years"
                })
                curr_date = end_date

            # --- DOSHA CALCULATIONS (Accurate) ---
            
            # 1. Kaal Sarp
            # We have planet_details dict with IDs (e.g. 'Sun', 'Moon', 'North Node')
            # flatlib consts: SUN='Sun', MOON='Moon', MARS='Mars', MERCURY='Mercury', JUPITER='Jupiter', VENUS='Venus', SATURN='Saturn'
            # NORTH_NODE='North Node', SOUTH_NODE='South Node'
            
            rahu_lon = planet_details[const.NORTH_NODE]['lon']
            # Ketu logic handled by loop? No, South Node is in objects list, so it's in planet_details!
            # ketu_lon = planet_details[const.SOUTH_NODE]['lon'] # Wait, South Node is simple
            
            # Check planets (Sun to Saturn)
            check_ids = [const.SUN, const.MOON, const.MARS, const.MERCURY, const.JUPITER, const.VENUS, const.SATURN]
            fc1 = 0 
            fc2 = 0 
            
            for pid in check_ids:
                p_lon = planet_details[pid]['lon']
                diff = (p_lon - rahu_lon) % 360
                if diff < 180:
                    fc1 += 1
                else:
                    fc2 += 1
            
            is_kaal_sarp = False
            ks_type = ""
            
            if fc1 == 7 or fc2 == 7:
                is_kaal_sarp = True
                rahu_house = planet_details[const.NORTH_NODE]['house']
                
                # Simple Type Map
                ks_types = [
                    "Anant", "Kulik", "Vasuki", "Shankhpal", "Padam", "Mahapadam",
                    "Takshak", "Karkotak", "Shankhchud", "Ghatak", "Vishdhar", "Sheshnag"
                ]
                base_type = ks_types[rahu_house - 1]
                
                if lang == 'hi':
                     hi_types = ["अनंत", "कुलिक", "वासुकी", "शंखपाल", "पद्म", "महापद्म", "तक्षक", "कर्कोटक", "शंखचूड", "घातक", "विषधर", "शेषनाग"]
                     base_type = hi_types[rahu_house - 1] + " काल सर्प योग"
                else:
                     base_type = base_type + " Kaal Sarp Yog"
                
                ks_type = base_type

            # 2. Accurate Mangal Dosh (Lagna Only)
            mars_house = planet_details[const.MARS]['house']
            is_mangal = False
            mangal_reason = ""
            
            if mars_house in [1, 4, 7, 8, 12]:
                is_mangal = True
                mangal_reason = f"Mars in {mars_house}th House"

            data = {
                "name": name,
                "location": f"{city} ({lat:.2f}, {lon:.2f})",
                "sun_sign": planet_data[0]['sign'], 
                "asc_sign": asc_sign_name,
                "planet_data": planet_data, 
                "house_data": house_data,
                "d9_house_data": d9_house_data, 
                "mangal_info": { "present": is_mangal, "reason": mangal_reason },
                "kaal_sarp_info": { "present": is_kaal_sarp, "type": ks_type },
                "dasha_list": dasha_chart, # New Full List
            }
            
            # --- Generate Simple Context String for AI Chatbot ---
            # Summarize the chart in English for the AI, regardless of UI language
            context_parts = [f"Name: {name}", f"Ascendant: {asc_sign_name}"]
            for pd in planet_data:
                context_parts.append(f"{pd['name']} in {pd['sign']}")
            
            if is_mangal: context_parts.append("Mangal Dosha Present")
            if is_kaal_sarp: context_parts.append(f"Kaal Sarp Dosha Present ({ks_type})")
            
            data['chat_context'] = ". ".join(context_parts)
            
            # Pack form data for re-submission in Report Language Toggle
            form_data = {
                'day': date_day, 'month': date_month, 'year': date_year,
                'hour': t_hour, 'minute': t_minute, 'ampm': t_ampm
            }

            return render_template('report.html', data=data, texts=texts, lang=lang, form_data=form_data)

    except Exception as e:
        import traceback
        traceback.print_exc()
        # Fallback to defaults if crash occurs before lang definition
        lang = request.args.get('lang', 'en')
        texts = TRANSLATIONS.get(lang, TRANSLATIONS['en'])
        return render_template('index.html', error=f"An error occurred: {str(e)}", texts=texts, lang=lang)

@app.route('/roast', methods=['POST'])
def roast():
    try:
        data = request.json
        sun_sign = data.get('sun')
        ascendant_sign = data.get('ascendant')
        
        if not sun_sign or not ascendant_sign:
            return jsonify({"error": "Missing sign data"}), 400
            
        roast_text = generate_mock_roast(sun_sign, ascendant_sign)
        return jsonify({"roast": roast_text})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_msg = data.get('message', '')
        # Context comes from frontend (generated in report route)
        chart_context = data.get('context', '')
        
        # Construct the Prompt
        # "Persona": You are an expert Vedic Astrologer.
        system_instruction = """
        You are a wise and empathetic Vedic Astrologer named 'Rishi'. 
        You are analyzing the user's Birth Chart (Kundli).
        
        Rules:
        1. Use the provided 'Chart Context' to answer the user's question accurately.
        2. If the user asks about Career, look at Sun, Saturn, and the 10th House (if provided) or general planetary strength.
        3. If the user asks about Marriage, look at Venus, Jupiter, and 7th House or Mangal Dosha.
        4. Keep your answers concise (under 3 sentences) but mystical and encouraging.
        5. Use Indian terminology occasionally (e.g., 'Graha', 'Dosh', 'Yog') but explain them.
        6. If the context is missing specific details, make general astrological statements based on the planets you DO know.
        
        Current Chart Context:
        {context}
        """
        
        full_prompt = system_instruction.format(context=chart_context) + f"\n\nUser Question: {user_msg}"
        
        # Call Gemini
        response = model.generate_content(full_prompt)
        ai_text = response.text.strip()
        
        # Basic cleanup
        ai_text = ai_text.replace("*", "") # Remove markdown bolds for cleaner plain text display if needed

        return jsonify({"response": ai_text})
        
    except Exception as e:
        print(f"Chat Error: {e}")
        # Fallback if API fails
        return jsonify({"response": f"The cosmic connection is weak: {str(e)}"})

if __name__ == '__main__':
    app.run(debug=True)