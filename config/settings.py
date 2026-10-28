# config/settings.py

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# =========================================================
#  ENVIRONMENT VARIABLES & APP CONFIG
# =========================================================
APP_NAME = os.getenv("APP_NAME", "DisasterCopilot/1.0")
CONTACT_EMAIL = os.getenv("CONTACT_EMAIL", "disaster-copilot@example.com")

# Construct the User-Agent string used across requests
USER_AGENT = f"{APP_NAME} (contact: {CONTACT_EMAIL})"
VOICE_USER_AGENT = f"{APP_NAME} (location voice input)"
GDACS_USER_AGENT = f"{APP_NAME} (global danger watch)"

# =========================================================
#  API BASE URLS & ENDPOINTS
# =========================================================
WORLD_GEO_JSON_URL = os.getenv("WORLD_GEO_JSON_URL", "https://raw.githubusercontent.com/johan/world.geo.json/master/countries.geo.json")
NOMINATIM_SEARCH_URL = os.getenv("NOMINATIM_SEARCH_URL", "https://nominatim.openstreetmap.org/search")
COUNTRIES_NOW_BASE_URL = os.getenv("COUNTRIES_NOW_BASE_URL", "https://countriesnow.space/api/v0.1")

USGS_EARTHQUAKE_URL = os.getenv("USGS_EARTHQUAKE_URL", "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson")
GDACS_FEED_URL = os.getenv("GDACS_FEED_URL", "https://www.gdacs.org/contentdata/xml/gdacsAPP_Home.geojson")

OPEN_METEO_GEOCODING_URL = os.getenv("OPEN_METEO_GEOCODING_URL", "https://geocoding-api.open-meteo.com/v1/search")
OPEN_METEO_FORECAST_URL = os.getenv("OPEN_METEO_FORECAST_URL", "https://api.open-meteo.com/v1/forecast")
OPEN_METEO_ARCHIVE_URL = os.getenv("OPEN_METEO_ARCHIVE_URL", "https://archive-api.open-meteo.com/v1/archive")
OPEN_METEO_ELEVATION_URL = os.getenv("OPEN_METEO_ELEVATION_URL", "https://api.open-meteo.com/v1/elevation")
OPEN_METEO_FLOOD_URL = os.getenv("OPEN_METEO_FLOOD_URL", "https://flood-api.open-meteo.com/v1/flood")

OVERPASS_ENDPOINTS = os.getenv(
    "OVERPASS_ENDPOINTS", 
    "https://overpass.kumi.systems/api/interpreter,https://overpass.private.coffee/api/interpreter,https://overpass-api.de/api/interpreter"
).split(",")
OVERPASS_REQUEST_TIMEOUT_S = int(os.getenv("OVERPASS_REQUEST_TIMEOUT_S", 4))
OVERPASS_TOTAL_BUDGET_S = int(os.getenv("OVERPASS_TOTAL_BUDGET_S", 5))

GOOGLE_TRANSLATE_URL = os.getenv("GOOGLE_TRANSLATE_URL", "https://translate.googleapis.com/translate_a/single")
MYMEMORY_TRANSLATE_URL = os.getenv("MYMEMORY_TRANSLATE_URL", "https://api.mymemory.translated.net/get")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")


# =========================================================
#  UI & RESOURCE MAPPINGS
# =========================================================
_RESOURCE_TYPE_STYLES = {
    "Hospital":        {"color": "#c0392b", "bg": "#fdecea", "icon": "🏥"},
    "Clinic":          {"color": "#c0392b", "bg": "#fdecea", "icon": "🏥"},
    "Restaurant":      {"color": "#e67e22", "bg": "#fdf3da", "icon": "🍽️"},
    "Cafe":            {"color": "#e67e22", "bg": "#fdf3da", "icon": "☕"},
    "Fast Food":       {"color": "#e67e22", "bg": "#fdf3da", "icon": "🍔"},
    "Marketplace":     {"color": "#e67e22", "bg": "#fdf3da", "icon": "🛒"},
    "Supermarket":     {"color": "#e67e22", "bg": "#fdf3da", "icon": "🛒"},
    "Food Resource":   {"color": "#e67e22", "bg": "#fdf3da", "icon": "🍞"},
    "Food Distribution Center": {"color": "#e67e22", "bg": "#fdf3da", "icon": "📦"},
    "Relief Shelter":  {"color": "#9b59b6", "bg": "#f3e8fd", "icon": "🏠"},
    "Emergency Assembly Point": {"color": "#9b59b6", "bg": "#f3e8fd", "icon": "📍"},
    "Ambulance Station": {"color": "#16a085", "bg": "#e8f8f5", "icon": "🚑"},
    "Police Station":  {"color": "#2980b9", "bg": "#e8f2fc", "icon": "👮"},
    "Fire Station":    {"color": "#d35400", "bg": "#fdeee0", "icon": "🚒"},
    "Blood Bank":      {"color": "#e91e63", "bg": "#fce4ec", "icon": "🩸"},
    "NGO / Aid Organization": {"color": "#27ae60", "bg": "#e9f9ef", "icon": "🤝"},
    "Rescue Team":     {"color": "#1abc9c", "bg": "#e8f8f5", "icon": "🚁"},
    "Community Kitchen": {"color": "#f1c40f", "bg": "#fdf3da", "icon": "🍲"},
}

_STATUS_CLASS = {
    "Operational": "er-status-operational",
    "Limited Capacity": "er-status-limited",
    "Overwhelmed": "er-status-overwhelmed",
}

_FOOD_TYPE_LABELS = {
    "restaurant": "Restaurant",
    "cafe": "Cafe",
    "fast_food": "Fast Food",
    "marketplace": "Marketplace",
    "supermarket": "Supermarket",
    "shelter": "Relief Shelter",
    "assembly_point": "Emergency Assembly Point",
}

# =========================================================
#  GDACS & DANGER FEED CONFIG
# =========================================================
GDACS_EVENT_NAMES = {
    "EQ": "Earthquake", "TC": "Tropical Cyclone", "FL": "Flood",
    "VO": "Volcano", "WF": "Wildfire", "DR": "Drought",
}
CORE_DANGER_EVENT_TYPES = {"FL", "EQ", "VO"}
GDACS_EVENT_ICONS = {
    "EQ": "🌍", "TC": "🌀", "FL": "🌊", "VO": "🌋",
    "WF": "🔥", "DR": "🏜️",
}
GDACS_ALERT_COLORS = {
    "Red": [239, 68, 68, 235],
    "Orange": [249, 115, 22, 230],
    "Green": [34, 197, 94, 210],
}

# =========================================================
#  LOCATIONS & GEOGRAPHY
# =========================================================
CONTINENTS = ["Africa", "Asia", "Europe", "North America", "South America", "Oceania"]

COUNTRIES_BY_CONTINENT = {
    "Africa": [
        "Algeria", "Angola", "Benin", "Botswana", "Burkina Faso", "Burundi",
        "Cabo Verde", "Cameroon", "Central African Republic", "Chad", "Comoros",
        "Democratic Republic of the Congo", "Djibouti", "Egypt", "Equatorial Guinea",
        "Eritrea", "Eswatini", "Ethiopia", "Gabon", "Gambia", "Ghana", "Guinea",
        "Guinea-Bissau", "Ivory Coast", "Kenya", "Lesotho", "Liberia", "Libya",
        "Madagascar", "Malawi", "Mali", "Mauritania", "Mauritius", "Morocco",
        "Mozambique", "Namibia", "Niger", "Nigeria", "Republic of the Congo",
        "Rwanda", "São Tomé and Príncipe", "Senegal", "Seychelles", "Sierra Leone",
        "Somalia", "South Africa", "South Sudan", "Sudan", "Tanzania", "Togo",
        "Tunisia", "Uganda", "Zambia", "Zimbabwe",
    ],
    "Asia": [
        "Afghanistan", "Armenia", "Azerbaijan", "Bahrain", "Bangladesh", "Bhutan",
        "Brunei", "Cambodia", "China", "Cyprus", "Georgia", "India", "Indonesia",
        "Iran", "Iraq", "Israel", "Japan", "Jordan", "Kazakhstan", "Kuwait",
        "Kyrgyzstan", "Laos", "Lebanon", "Malaysia", "Maldives", "Mongolia",
        "Myanmar", "Nepal", "North Korea", "Oman", "Pakistan", "Palestine",
        "Philippines", "Qatar", "Saudi Arabia", "Singapore", "South Korea",
        "Sri Lanka", "Syria", "Taiwan", "Tajikistan", "Thailand", "Timor-Leste",
        "Turkey", "Turkmenistan", "United Arab Emirates", "Uzbekistan", "Vietnam",
        "Yemen",
    ],
    "Europe": [
        "Albania", "Andorra", "Austria", "Belarus", "Belgium", "Bosnia and Herzegovina",
        "Bulgaria", "Croatia", "Czech Republic", "Denmark", "Estonia", "Finland",
        "France", "Germany", "Greece", "Hungary", "Iceland", "Ireland", "Italy",
        "Kosovo", "Latvia", "Liechtenstein", "Lithuania", "Luxembourg", "Malta",
        "Moldova", "Monaco", "Montenegro", "Netherlands", "North Macedonia", "Norway",
        "Poland", "Portugal", "Romania", "Russia", "San Marino", "Serbia", "Slovakia",
        "Slovenia", "Spain", "Sweden", "Switzerland", "Ukraine", "United Kingdom",
        "Vatican City",
    ],
    "North America": [
        "Antigua and Barbuda", "Bahamas", "Barbados", "Belize", "Canada", "Costa Rica",
        "Cuba", "Dominica", "Dominican Republic", "El Salvador", "Grenada", "Guatemala",
        "Haiti", "Honduras", "Jamaica", "Mexico", "Nicaragua", "Panama",
        "Saint Kitts and Nevis", "Saint Lucia", "Saint Vincent and the Grenadines",
        "Trinidad and Tobago", "United States",
    ],
    "South America": [
        "Argentina", "Bolivia", "Brazil", "Chile", "Colombia", "Ecuador", "Guyana",
        "Paraguay", "Peru", "Suriname", "Uruguay", "Venezuela",
    ],
    "Oceania": [
        "Australia", "Fiji", "Kiribati", "Marshall Islands", "Micronesia", "Nauru",
        "New Zealand", "Palau", "Papua New Guinea", "Samoa", "Solomon Islands",
        "Tonga", "Tuvalu", "Vanuatu",
    ],
}

FALLBACK_LOCATIONS = {
    "Asia": {
        "India": {
            "Karnataka": ["Bengaluru", "Belagavi", "Dakshina Kannada", "Dharwad", "Mysuru", "Shivamogga", "Udupi"],
            "Kerala": ["Alappuzha", "Ernakulam", "Idukki", "Kannur", "Kollam", "Kottayam", "Kozhikode", "Thiruvananthapuram", "Wayanad"],
            "Maharashtra": ["Ahmednagar", "Mumbai", "Nagpur", "Nashik", "Pune", "Raigad", "Ratnagiri", "Satara", "Thane"],
            "Tamil Nadu": ["Chennai", "Coimbatore", "Cuddalore", "Madurai", "Salem", "Thanjavur", "Tiruchirappalli", "Tirunelveli"],
            "Telangana": ["Hyderabad", "Karimnagar", "Khammam", "Nalgonda", "Nizamabad", "Warangal"],
        }
    }
}

# Representative locations for a lightweight, nationwide forecast scan.
# These are monitoring points, not administrative boundaries or complete district coverage.
INDIA_RISK_SCAN_LOCATIONS = [
    {"district": "Srinagar", "state": "Jammu and Kashmir", "lat": 34.0837, "lon": 74.7973},
    {"district": "Jammu", "state": "Jammu and Kashmir", "lat": 32.7266, "lon": 74.8570},
    {"district": "Shimla", "state": "Himachal Pradesh", "lat": 31.1048, "lon": 77.1734},
    {"district": "Dehradun", "state": "Uttarakhand", "lat": 30.3165, "lon": 78.0322},
    {"district": "Delhi", "state": "Delhi", "lat": 28.6139, "lon": 77.2090},
    {"district": "Jaipur", "state": "Rajasthan", "lat": 26.9124, "lon": 75.7873},
    {"district": "Lucknow", "state": "Uttar Pradesh", "lat": 26.8467, "lon": 80.9462},
    {"district": "Varanasi", "state": "Uttar Pradesh", "lat": 25.3176, "lon": 82.9739},
    {"district": "Patna", "state": "Bihar", "lat": 25.5941, "lon": 85.1376},
    {"district": "Gangtok", "state": "Sikkim", "lat": 27.3389, "lon": 88.6065},
    {"district": "Guwahati", "state": "Assam", "lat": 26.1445, "lon": 91.7362},
    {"district": "Shillong", "state": "Meghalaya", "lat": 25.5788, "lon": 91.8933},
    {"district": "Imphal", "state": "Manipur", "lat": 24.8170, "lon": 93.9368},
    {"district": "Aizawl", "state": "Mizoram", "lat": 23.7271, "lon": 92.7176},
    {"district": "Agartala", "state": "Tripura", "lat": 23.8315, "lon": 91.2868},
    {"district": "Kohima", "state": "Nagaland", "lat": 25.6751, "lon": 94.1086},
    {"district": "Bhopal", "state": "Madhya Pradesh", "lat": 23.2599, "lon": 77.4126},
    {"district": "Raipur", "state": "Chhattisgarh", "lat": 21.2514, "lon": 81.6296},
    {"district": "Kirandul", "state": "Chhattisgarh", "lat": 18.6363, "lon": 81.2583},
    {"district": "Ahmedabad", "state": "Gujarat", "lat": 23.0225, "lon": 72.5714},
    {"district": "Mumbai", "state": "Maharashtra", "lat": 19.0760, "lon": 72.8777},
    {"district": "Pune", "state": "Maharashtra", "lat": 18.5204, "lon": 73.8567},
    {"district": "Panaji", "state": "Goa", "lat": 15.4909, "lon": 73.8278},
    {"district": "Bengaluru", "state": "Karnataka", "lat": 12.9716, "lon": 77.5946},
    {"district": "Mysuru", "state": "Karnataka", "lat": 12.2958, "lon": 76.6394},
    {"district": "Thiruvananthapuram", "state": "Kerala", "lat": 8.5241, "lon": 76.9366},
    {"district": "Chennai", "state": "Tamil Nadu", "lat": 13.0827, "lon": 80.2707},
    {"district": "Coimbatore", "state": "Tamil Nadu", "lat": 11.0168, "lon": 76.9558},
    {"district": "Hyderabad", "state": "Telangana", "lat": 17.3850, "lon": 78.4867},
    {"district": "Visakhapatnam", "state": "Andhra Pradesh", "lat": 17.6868, "lon": 83.2185},
    {"district": "Bhubaneswar", "state": "Odisha", "lat": 20.2961, "lon": 85.8245},
    {"district": "Kolkata", "state": "West Bengal", "lat": 22.5726, "lon": 88.3639},
    {"district": "Port Blair", "state": "Andaman and Nicobar Islands", "lat": 11.6234, "lon": 92.7265},
]

# =========================================================
#  SIMULATION ENGINE SETTINGS
# =========================================================
CATEGORY_LABELS = {
    "hospital": "Hospital",
    "clinic": "Clinic",
    "shelter": "Relief Shelter",
    "ambulance_station": "Ambulance Station",
    "food_distribution_center": "Food Distribution Center",
    "police_station": "Police Station",
    "fire_station": "Fire Station",
    "blood_bank": "Blood Bank",
    "ngo": "NGO / Aid Organization",
    "rescue_team": "Rescue Team",
    "community_kitchen": "Community Kitchen",
}

NAME_POOLS = {
    "hospital": [
        "{district} General Hospital", "{district} District Hospital",
        "{district} Community Health Center", "St. Mary's Medical Center",
    ],
    "clinic": [
        "{district} Primary Health Clinic", "{district} Urgent Care Clinic",
        "Neighborhood Medical Clinic",
    ],
    "shelter": [
        "{district} Relief Shelter", "{district} Evacuation Center",
        "Hope Community Shelter",
    ],
    "ambulance_station": [
        "{district} Ambulance Station", "Rapid Response EMS Post",
        "{district} Emergency Medical Services Station",
    ],
    "food_distribution_center": [
        "{district} Food Distribution Center", "Community Relief Supply Point",
        "{district} Ration Distribution Hub",
    ],
    "police_station": ["{district} Police Station", "{district} Central Police Post"],
    "fire_station": ["{district} Fire Station", "{district} Fire & Rescue Department"],
    "blood_bank": [
        "{district} Blood Bank", "Regional Blood Bank",
        "Red Cross Blood Center - {district}",
    ],
    "ngo": [
        "{district} Disaster Relief Volunteers", "Global Aid Response Network",
        "Humanitarian Aid Group - {district} Chapter",
    ],
    "rescue_team": [
        "{district} Search & Rescue Team", "Rapid Rescue Response Squad",
        "National Disaster Rescue Force - Local Unit",
    ],
    "community_kitchen": [
        "{district} Community Kitchen", "Free Meal Relief Kitchen",
        "{district} Community Meal Center",
    ],
}

RESOURCE_LOCATION_LABELS = [
    "Central", "North", "South", "East", "West", "Riverside", "Uptown", "Lakeside", "Hillside", "Airport",
]

MAX_SCATTER_RADIUS_KM = {
    "hospital": 15, "clinic": 10, "shelter": 12, "ambulance_station": 10,
    "food_distribution_center": 10, "police_station": 8, "fire_station": 8,
    "blood_bank": 15, "ngo": 15, "rescue_team": 12, "community_kitchen": 8,
}

STATUS_OPTIONS = ["Operational", "Limited Capacity", "Overwhelmed"]

SEVERITY_PROFILES = {
    "HIGH":   {"count_range": (6, 10), "occupancy_range": (65, 98), "status_weights": [0.15, 0.40, 0.45]},
    "MEDIUM": {"count_range": (4, 7),  "occupancy_range": (40, 75), "status_weights": [0.45, 0.40, 0.15]},
    "LOW":    {"count_range": (2, 4),  "occupancy_range": (15, 50), "status_weights": [0.80, 0.18, 0.02]},
}

RESOURCE_COUNT_RANGES = {
    "HIGH": {
        "hospital": (2, 4), "food_distribution_center": (2, 4), "shelter": (2, 4),
        "ambulance_station": (1, 3), "police_station": (1, 3), "fire_station": (1, 3),
        "blood_bank": (1, 2), "ngo": (1, 3), "rescue_team": (1, 3), "community_kitchen": (1, 3),
    },
    "MEDIUM": {
        "hospital": (1, 3), "food_distribution_center": (1, 3), "shelter": (1, 3),
        "ambulance_station": (1, 2), "police_station": (1, 2), "fire_station": (1, 2),
        "blood_bank": (1, 2), "ngo": (1, 2), "rescue_team": (1, 2), "community_kitchen": (1, 2),
    },
    "LOW": {
        "hospital": (1, 2), "food_distribution_center": (1, 2), "shelter": (1, 2),
        "ambulance_station": (1, 1), "police_station": (1, 1), "fire_station": (1, 1),
        "blood_bank": (1, 1), "ngo": (1, 1), "rescue_team": (1, 1), "community_kitchen": (1, 1),
    },
}

# =========================================================
#  PREDICTION & GUIDANCE CONSTANTS
# =========================================================
PREPAREDNESS_LEVELS = {
    "HIGH": ("Level 3 - Critical", "Immediate action required. Activate full emergency response protocols and follow evacuation guidance without delay."),
    "MEDIUM": ("Level 2 - Elevated", "Heightened readiness advised. Monitor conditions closely and prepare contingency plans."),
    "LOW": ("Level 1 - Routine", "Standard monitoring is sufficient. No immediate action is required, but stay informed."),
}

HAZARD_DISPLAY_NAMES = {
    "flood": "Flood", "landslide": "Landslide", "cyclone": "Storm / Cyclone",
    "heatwave": "Heatwave", "drought": "Drought", "earthquake": "Earthquake",
    "volcano": "Volcanic Activity",
}

# =========================================================
#  AUDIO & TRANSLATION SETTINGS
# =========================================================
AUDIO_LANGUAGES = {
    "English": "en", "Hindi": "hi", "Bengali": "bn", "Gujarati": "gu",
    "Kannada": "kn", "Malayalam": "ml", "Marathi": "mr", "Tamil": "ta",
    "Telugu": "te", "Punjabi": "pa", "Urdu": "ur", "Arabic": "ar",
    "Chinese (Simplified)": "zh-CN", "Czech": "cs", "Danish": "da",
    "Dutch": "nl", "Finnish": "fi", "French": "fr", "German": "de",
    "Greek": "el", "Italian": "it", "Japanese": "ja", "Korean": "ko",
    "Polish": "pl", "Portuguese": "pt", "Romanian": "ro", "Russian": "ru",
    "Slovak": "sk", "Spanish": "es", "Swedish": "sv", "Thai": "th",
    "Turkish": "tr", "Ukrainian": "uk", "Vietnamese": "vi",
}

VOICE_INPUT_LANGUAGES = {
    "English": "en-IN", "Hindi": "hi-IN", "Bengali": "bn-IN",
    "Gujarati": "gu-IN", "Kannada": "kn-IN", "Malayalam": "ml-IN",
    "Marathi": "mr-IN", "Tamil": "ta-IN", "Telugu": "te-IN",
    "Punjabi": "pa-IN", "Urdu": "ur-IN", "Arabic": "ar-SA",
    "Chinese (Simplified)": "zh-CN", "Czech": "cs-CZ", "Danish": "da-DK",
    "Dutch": "nl-NL", "Finnish": "fi-FI", "French": "fr-FR",
    "German": "de-DE", "Greek": "el-GR", "Italian": "it-IT",
    "Japanese": "ja-JP", "Korean": "ko-KR", "Polish": "pl-PL",
    "Portuguese": "pt-PT", "Romanian": "ro-RO", "Russian": "ru-RU",
    "Slovak": "sk-SK", "Spanish": "es-ES", "Swedish": "sv-SE",
    "Thai": "th-TH", "Turkish": "tr-TR", "Ukrainian": "uk-UA",
    "Vietnamese": "vi-VN",
}