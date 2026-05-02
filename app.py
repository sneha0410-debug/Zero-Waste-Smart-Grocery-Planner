from database import get_user_details, update_user_profile
from database import get_all_pantry_items
import streamlit as st
import re
import pandas as pd
from datetime import date
from services.expiry_service import get_expiry_advice
from PIL import Image, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True
import os

def save_profile_image(username, uploaded_img):
    os.makedirs("profile_images", exist_ok=True)
    img_path = f"profile_images/{username}.png"

    with open(img_path, "wb") as f:
        f.write(uploaded_img.getbuffer())

from database import (
    create_users_table,
    register_user,
    login_user,
    create_pantry_table,
    add_pantry_item,
    get_pantry_items,
    delete_pantry_item,
    get_all_other_items,
    connect_db
)

# --------------------------------------------------
# ADMIN CONFIG
# --------------------------------------------------
ADMIN_USERNAMES = ["admin", "sneha"]

# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------
st.set_page_config(
    page_title="Zero-Waste Smart Grocery Planner",
    layout="centered"
)

# --------------------------------------------------
# HIDE STREAMLIT DEFAULT UI
# --------------------------------------------------
st.markdown("""
<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# LIGHT THEME STYLING
# --------------------------------------------------
st.markdown("""
<style>
.stApp {
    background-color: #ffffff;
}

.hero {
    text-align: center;
    padding: 40px 20px;
}

.hero h1 {
    font-size: 42px;
    color: #2e7d32;
    font-weight: bold;
}

.hero p {
    font-size: 18px;
    color: #555;
}

.card {
    background: #ffffff;
    padding: 25px;
    border-radius: 16px;
    box-shadow: 0px 6px 15px rgba(0,0,0,0.1);
    text-align: center;

    height: 250px;      
    display: flex;
    flex-direction: column;
    justify-content: center;  
}

.card h3 {
    color: #2e7d32;
    margin-bottom: 10px;
}

.card p {
    color: #555;
    margin: 0;
}

.stButton button {
    border-radius: 30px;
    font-size: 16px;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# DATABASE INIT
# --------------------------------------------------
create_users_table()
create_pantry_table()

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------
if "page" not in st.session_state:
    st.session_state.page = "welcome"
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "username" not in st.session_state:
    st.session_state.username = ""

# --------------------------------------------------
# LOAD FOOD CATEGORIES
# --------------------------------------------------
food_df = pd.read_csv("food_categories.csv")
food_df['item'] = food_df['item'].str.lower()
food_dict = dict(zip(food_df['item'], food_df['category']))
ALL_CATEGORIES = sorted(food_df['category'].unique())

# --------------------------------------------------
# EMAIL VALIDATION
# --------------------------------------------------

def is_admin():
    return st.session_state.username.lower() in ADMIN_USERNAMES

def is_valid_email(email):
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return re.match(pattern, email)

# --------------------------------------------------
# EXPIRY STATUS FUNCTION
# --------------------------------------------------
def get_expiry_status(expiry_date):
    expiry = date.fromisoformat(expiry_date)
    days_left = (expiry - date.today()).days

    if days_left < 0:
        return "Expired", "🔴", days_left
    elif days_left <= 5:
        return "Expiring Soon", "🟡", days_left
    else:
        return "Fresh", "🟢", days_left

# --------------------------------------------------
# AI RECIPE FUNCTIONS (MUST BE ABOVE PAGE LOGIC)
# --------------------------------------------------
# --------------------------------------------------
# HYBRID RECIPE SYSTEM (FAST + SAFE AI)
# --------------------------------------------------

def smart_match_recipes(user_ingredients):
    user_ingredients = [i.lower().strip() for i in user_ingredients]

    recipe_db = [

    # 🍚 RICE BASED
        {"name": "🍳 Egg Fried Rice", "ingredients": ["rice", "egg", "onion", "garlic"], "steps": "Cook rice • Scramble egg • Stir fry with onion & garlic"},
        {"name": "🍚 Curd Rice", "ingredients": ["rice", "curd", "salt"], "steps": "Mix rice with curd • Add salt"},
        {"name": "🍋 Lemon Rice", "ingredients": ["rice", "lemon", "salt"], "steps": "Mix rice with lemon juice & spices"},
        {"name": "🍅 Tomato Rice", "ingredients": ["rice", "tomato", "onion"], "steps": "Cook rice with tomato masala"},
        {"name": "🥦 Veg Rice", "ingredients": ["rice", "vegetables"], "steps": "Cook rice • Mix stir fried vegetables"},
        {"name": "🧀 Paneer Rice Bowl", "ingredients": ["rice", "paneer"], "steps": "Add paneer to cooked rice with spices"},
        {"name": "🧄 Garlic Rice", "ingredients": ["rice", "garlic"], "steps": "Fry garlic • Mix with rice"},

    # 🍞 BREAD / FLOUR
        {"name": "🍞 Honey Toast", "ingredients": ["bread", "honey"], "steps": "Toast bread • Spread honey"},
        {"name": "🫓 Plain Roti", "ingredients": ["flour", "water"], "steps": "Knead dough • Cook on pan"},
        {"name": "🍌 Banana Pancake", "ingredients": ["flour", "banana"], "steps": "Mix banana with flour • Cook"},
        {"name": "🍯 Sweet Flatbread", "ingredients": ["flour", "sugar"], "steps": "Mix flour & sugar • Cook lightly"},

        # 🍝 PASTA / NOODLES
        {"name": "🍝 Tomato Pasta", "ingredients": ["pasta", "tomato", "garlic"], "steps": "Cook pasta • Add tomato sauce"},
        {"name": "🍝 Creamy Pasta", "ingredients": ["pasta", "cream"], "steps": "Cook pasta • Add cream & herbs"},
        {"name": "🥦 Broccoli Pasta", "ingredients": ["pasta", "broccoli"], "steps": "Mix pasta with sautéed broccoli"},
        {"name": "🍜 Veg Noodles", "ingredients": ["noodles", "vegetables"], "steps": "Boil noodles • Stir fry veggies"},
        {"name": "🍜 Egg Noodles", "ingredients": ["noodles", "egg"], "steps": "Mix noodles with scrambled egg"},

        # 🧀 PANEER
        {"name": "🧈 Paneer Butter Masala", "ingredients": ["paneer", "butter", "tomato"], "steps": "Cook paneer in buttery tomato gravy"},
        {"name": "🥬 Palak Paneer", "ingredients": ["paneer", "spinach"], "steps": "Cook spinach • Add paneer"},

    # 🥔 VEGETABLES
        {"name": "🥔 Aloo Fry", "ingredients": ["potato", "oil", "salt"], "steps": "Slice potato • Fry with spices"},
        {"name": "🥔 Potato Onion Fry", "ingredients": ["potato", "onion"], "steps": "Fry potato & onion"},
        {"name": "🥔 Aloo Tomato Curry", "ingredients": ["potato", "tomato"], "steps": "Cook potato in tomato gravy"},
        {"name": "🥔🥬 Aloo Palak", "ingredients": ["potato", "spinach"], "steps": "Cook potato with spinach"},
        {"name": "🥦 Garlic Broccoli", "ingredients": ["broccoli", "garlic"], "steps": "Stir fry broccoli with garlic"},
        {"name": "🥕 Mixed Veg Fry", "ingredients": ["carrot", "beans"], "steps": "Stir fry carrot & beans"},
        {"name": "🥬 Cabbage Carrot Fry", "ingredients": ["cabbage", "carrot"], "steps": "Cook cabbage & carrot"},

        # 🥗 SALADS
        {"name": "🥗 Veg Salad", "ingredients": ["cucumber", "tomato", "onion"], "steps": "Chop veggies • Mix"},
        {"name": "🥒 Cucumber Salad", "ingredients": ["cucumber", "salt"], "steps": "Slice cucumber • Add salt"},
        {"name": "🥒 Cucumber Raita", "ingredients": ["cucumber", "yogurt"], "steps": "Mix cucumber with yogurt"},
        {"name": "🥗 Tomato Cucumber Salad", "ingredients": ["tomato", "cucumber"], "steps": "Chop & mix"},

    # 🍓 FRUITS & DRINKS
        {"name": "🥤 Banana Milkshake", "ingredients": ["banana", "milk", "sugar"], "steps": "Blend banana with milk"},
        {"name": "🍌 Honey Banana", "ingredients": ["banana", "honey"], "steps": "Slice banana • Add honey"},
        {"name": "🥭 Mango Smoothie", "ingredients": ["mango", "milk"], "steps": "Blend mango with milk"},
        {"name": "🍓 Strawberry Shake", "ingredients": ["strawberry", "milk"], "steps": "Blend strawberry"},
        {"name": "🍫 Chocolate Drink", "ingredients": ["chocolate", "milk"], "steps": "Mix chocolate with hot milk"},
        {"name": "🍊 Orange Juice", "ingredients": ["orange"], "steps": "Extract juice"},

    # 🍨 DESSERTS
        {"name": "🍮 Rice Kheer", "ingredients": ["rice", "milk", "sugar"], "steps": "Cook rice in milk • Add sugar"},
        {"name": "🍨 Banana Ice Cream", "ingredients": ["banana", "milk", "sugar"], "steps": "Freeze & blend banana"},
        {"name": "🍨 Mango Ice Cream", "ingredients": ["mango", "cream"], "steps": "Blend mango & cream • Freeze"},

    # 🥣 HEALTHY
        {"name": "🥣 Oats Porridge", "ingredients": ["oats", "milk"], "steps": "Cook oats with milk"},
        {"name": "🌾 Millet Porridge", "ingredients": ["millet", "water"], "steps": "Cook millet"},
        {"name": "🥗 Fruit Yogurt Bowl", "ingredients": ["fruit", "yogurt"], "steps": "Mix fruits with yogurt"},

    ]

    results = []

    for recipe in recipe_db:
        required = set(recipe["ingredients"])
        available = set(user_ingredients)

        score = len(required & available) / len(required)

        main_ingredient = recipe["ingredients"][0]

        if score >= 0.6 and main_ingredient in available:
            results.append({
                "name": recipe["name"],
                "steps": recipe["steps"],
                "missing": list(required - available),
                "score": score
            })

    return sorted(results, key=lambda x: x["score"], reverse=True)


# --------------------------------------------------
# SAFE OPTIONAL AI (WILL NOT CRASH)
# --------------------------------------------------

import os

API_KEY = os.getenv("OPENAI_API_KEY")
AI_AVAILABLE = False

if API_KEY:
    try:
        from openai import OpenAI
        client = OpenAI(api_key=API_KEY)
        AI_AVAILABLE = True
    except:
        AI_AVAILABLE = False


@st.cache_data
def ai_enhance_recipe(ingredients_tuple):

    # 🔒 Safety check
    if not AI_AVAILABLE:
        return "⚡ AI is disabled. Showing fast recipe suggestions only."

    ingredients = list(ingredients_tuple)

    prompt = f"""
Improve recipes using: {', '.join(ingredients)}

- Make tastier
- Add short steps
- Add zero-waste tip
"""

    try:
        res = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return res.choices[0].message.content

    except:
        return "⚠️ AI failed. Showing basic recipes."

# --------------------------------------------------
# DASHBOARD POPUP CHECK (EXPIRING TOMORROW)
# --------------------------------------------------
def has_item_expiring_tomorrow(user_id):
    items = get_pantry_items(user_id)
    tomorrow = date.today().toordinal() + 1

    for item in items:
        expiry = date.fromisoformat(item[4])
        if expiry.toordinal() == tomorrow:
            return True
    return False

# ==================================================
# ================= WELCOME PAGE ===================
# ==================================================
if st.session_state.page == "welcome":

    st.markdown("""
    <style>
    /* FULL SCREEN – NO SCROLL */
    html, body, .stApp {
        height: 100vh;
        overflow: hidden;
        background: linear-gradient(to bottom, #e6f0d5, #9caf88);
    }
    /* HEADING */
    .hero h1 {
    font-size: 48px;
    font-weight: 800;
    color: #2f6f3e;
    white-space: nowrap;   /* ✅ ADD THIS LINE */
    }
    /* FORCE CENTER HEADING */
    .hero h1 {
    text-align: center;        /* center text */
    margin-left: auto;         /* center block */
    margin-right: auto;
   }

    /* HEADING */
    .hero h1 {
        font-size: 48px;
        font-weight: 800;
        color: #2f6f3e;
    }
                
    /* TRUE VISUAL CENTER FIX FOR HEADING */
    .hero h1 {
    display: flex;
    align-items: center;
    justify-content: center;   /* real center */
    gap: 12px;                 /* space between emoji & text */
    text-align: center;
    }


    /* TAGLINE */
    .hero p {
    font-size: 18px;
    color: #4a5d4a;
}

    /* BUTTONS */
    .stButton button {
        background: #ffffff;
        color: #2f6f3e;
        border-radius: 30px;
        border: 1.5px solid #9caf88;
        padding: 0.6em 2.2em;
        font-size: 16px;
        font-weight: 600;
        box-shadow: 0 6px 14px rgba(0,0,0,0.12);
        margin-bottom: 8px;           /* ⬅ buttons closer */
        transition: 0.25s ease;
    }

    .stButton button:hover {
        background: #f4f7ef;
        transform: translateY(-2px);
    }
    </style>
    """, unsafe_allow_html=True)

    # ---------- CONTENT ----------
    st.markdown("""
    <div class="hero">
        <h1>🌱 Zero-Waste Smart Grocery Planner</h1>
        <p>Plan smarter • Waste less • Live sustainably</p>
    </div>
    """, unsafe_allow_html=True)

    # ---------- BUTTONS ----------
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("📝 Register", use_container_width=True):
            st.session_state.page = "register"
            st.rerun()

        if st.button("🔐 Login", use_container_width=True):
            st.session_state.page = "login"
            st.rerun()

# ==================================================
# ================= REGISTER PAGE ==================
# ==================================================
elif st.session_state.page == "register":
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(to bottom, #e6f0d5, #9caf88);
        }
        /* Black border for input boxes */
        input[type="text"], input[type="password"] {
            border: 2px solid black !important;
            border-radius: 6px;
            padding: 8px;
            font-size: 16px;
            background-color: #fff;
        }

        /* Button styling */
        div.stButton > button {
            border-radius: 12px;
            font-size: 16px;
            border: 2px solid black;
            padding: 0.5em 1.2em;
        }
        </style>
        """, 
        unsafe_allow_html=True
    )
    st.markdown("## 📝 Create New Account")

    username = st.text_input("Username")
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Register", use_container_width=True):
        if not username or not email or not password:
            st.error("All fields are required")
        elif not is_valid_email(email):
            st.error("Enter a valid email address")
        elif register_user(username, email, password):
            st.success("Account created successfully! Please login.")
            st.session_state.page = "login"
        else:
            st.error("Username or Email already exists")

    if st.button("⬅ Back"):
        st.session_state.page = "welcome"

# ==================================================
# ================= LOGIN PAGE =====================
# ==================================================
elif st.session_state.page == "login":
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(to bottom, #e6f0d5, #9caf88);
        }
        /* Style the input boxes inside Streamlit text_input */
        input[type="text"], input[type="password"] {
        border: 2px solid black !important;
        border-radius: 6px;
        padding: 8px;
        font-size: 16px;
        background-color: #fff;
        }

        /* Optional: style buttons too */
        div.stButton > button {
            border-radius: 12px;
            font-size: 16px;
            border: 2px solid black;
            padding: 0.5em 1.2em;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    st.markdown("## 🔐 Login")
    
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login", use_container_width=True):
        user = login_user(username, password)
        if user:
            st.session_state.user_id = user[0]
            st.session_state.username = user[1]
            st.session_state.page = "dashboard"
        else:
            st.error("Invalid username or password")

    if st.button("⬅ Back"):
        st.session_state.page = "welcome"

# ==================================================
# ================= DASHBOARD ======================
# ==================================================
elif st.session_state.page == "dashboard":
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(to bottom, #e6f0d5, #9caf88);
        }
        </style>
        """, 
        unsafe_allow_html=True
    )
    top_left, top_right = st.columns([4,1])

    with top_left:
        st.markdown(f"## 🌿 Welcome, {st.session_state.username}")

    with top_right:
        if st.button("Profile", key="profile_btn"):
            st.session_state.page = "profile"

    # ---------- POPUP ALERT ----------
    if has_item_expiring_tomorrow(st.session_state.user_id):
        st.warning(
            "⚠️ **Check Expiry Alerts section** — one or more products "
            "are going to expire **tomorrow**!"
        )
        st.toast("⏰ Product expiring tomorrow!", icon="⚠️")

    col1, col2, col3, col4 = st.columns([1.2, 1.2, 1.2, 1.2])

    with col1:
        st.markdown("<div class='card'><h3>📦 Pantry</h3><p>Manage grocery items</p></div>", unsafe_allow_html=True)
        if st.button("Open Pantry", use_container_width=True):
            st.session_state.page = "pantry"
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        st.markdown("<div class='card'><h3>⏰ Expiry Alerts</h3><p>Track expiring food</p></div>", unsafe_allow_html=True)
        if st.button("View Alerts", use_container_width=True):
            st.session_state.page = "expiry_alerts"

    with col3:
        st.markdown("<div class='card'><h3>🍲 Recipes</h3><p>Recipe Generator</p></div>", unsafe_allow_html=True)
        if st.button("Get Recipes", use_container_width=True, key="goto_recipes"):
            st.session_state.page = "recipes"
    with col4:
        st.markdown("<div class='card'><h3>📊 Waste Stats</h3><p>Track food waste & savings</p></div>",unsafe_allow_html=True)
        if st.button("View Stats", use_container_width=True):
            st.session_state.page = "waste_dashboard"

    if is_admin():
        st.markdown("---")
        if st.button("🛠 Admin Panel"):
            st.session_state.page = "admin"

    if st.button("🚪 Logout"):
        st.session_state.page = "welcome"
        st.session_state.user_id = None
        st.session_state.username = ""

# ==================================================
# ================= PANTRY PAGE ====================
# ==================================================
elif st.session_state.page == "pantry":
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(to bottom, #e6f0d5, #9caf88);
        }
        div[data-testid="stForm"] {
            border: 2px solid black;
            border-radius: 14px;
            padding: 24px;
            background-color: rgba(255, 255, 255, 0.25);
        }
        input[type="text"], input[type="password"] {
            border: 2px solid black !important;
            border-radius: 6px;
            padding: 8px;
            font-size: 16px;
            background-color: #fff;
        }
        input[type="number"], input[type="date"] {
            border: 2px solid black !important;
            border-radius: 6px;
            padding: 8px;
            font-size: 16px;
            background-color: #fff;
        }
        div[data-baseweb="select"] > div {
            border: 2px solid black !important;
            border-radius: 6px;
            background-color: #fff;
        }
        /* Buttons (optional but consistent) */
        div.stButton > button {
            border-radius: 12px;
            font-size: 16px;
            border: 2px solid black;
            padding: 0.5em 1.2em;
        }
        </style>
        """, 
        unsafe_allow_html=True
    )
    st.markdown("## 📦 My Pantry")

    with st.form("add_item"):
        item_name = st.text_input("Item Name").strip()

        # ---------------- CATEGORY LOGIC ----------------
        normalized_item=item_name.strip().lower()
        if normalized_item in food_dict:
            # Item exists in CSV → allow selection, preselect correct category
            default_category = food_dict[normalized_item]
            category = st.selectbox(
                "Category",
                options=sorted(set(food_dict.values())),
                index=list(sorted(set(food_dict.values()))).index(default_category)
            )
        else:
            # Item not in CSV → automatically assign Other
            st.markdown("**Category:** Other (new item, will be saved as 'Other')")
            # Optional dropdown for UX only (ignored when saving)
            st.selectbox(
                "Category",
                options=sorted(set(food_dict.values())),
                index=0
            )
            category = "Other"

        # ---------------- QUANTITY & EXPIRY ----------------
        quantity = st.number_input("Quantity", min_value=1, step=1)
        expiry_date = st.date_input("Expiry Date", min_value=date.today())

        # ---------------- ADD ITEM ----------------
        if st.form_submit_button("➕ Add Item"):
            add_pantry_item(
                st.session_state.user_id,
                normalized_item,
                category,  # Respects CSV logic or "Other"
                quantity,
                expiry_date.isoformat()
            )
            st.markdown(
                f"""
                <div style="
                    background:#e6f0d5;
                    color:#2f4f2f;
                    padding:12px 16px;
                    border-radius:10px;
                    font-weight:600;
                    margin-top:10px;
                ">
                    '{item_name}' added successfully under '{category}'
                </div>
                """,
                unsafe_allow_html=True
            )

            st.session_state.page = "pantry"
    st.markdown("---")

    # ---------------- PANTRY TIMELINE VIEW ----------------
    items = get_pantry_items(st.session_state.user_id)

    if not items:
        st.markdown(
            """
            <div style="
                background:#ffffff;
                padding:24px;
                border-radius:14px;
                text-align:center;
                box-shadow:0 4px 10px rgba(0,0,0,0.08);
            ">
                🛒 <b>Your pantry is empty</b><br>
                Add items above to start tracking freshness 🌱
            </div>
            """,
            unsafe_allow_html=True
        )

    else:
        expired, soon, fresh = [], [], []

        for item in items:
            item_id, name, category, qty, expiry = item
            status, emoji, days_left = get_expiry_status(expiry)

            record = (item_id, name, category, qty, expiry, days_left)

            if status == "Expired":
                expired.append(record)
            elif status == "Expiring Soon":
                soon.append(record)
            else:
                fresh.append(record)

        def render_section(title, color, data, expanded=True):
            st.markdown(
                """
                <style>
                div[data-baseweb="select"] > div,
                .stSelectbox > div > div {
                    border: 2px solid black !important;
                    border-radius: 6px;
                    background-color: #fff;
                }
                </style>
                """,
                unsafe_allow_html=True
            )

            if not data:
                st.info("No items here 🎉")
                return
            with st.expander(f"{title} ({len(data)})", expanded=expanded):
                for item_id, name, category, qty, expiry, days_left in data:
                    col1, col2, col3 = st.columns([6, 3, 1])

                    with col1:
                        st.markdown(
                            f"""
                            <b>{name.capitalize()}</b><br>
                            <span style="color:black;">{category} • Qty: {qty}</span>
                            """,
                            unsafe_allow_html=True
                        )
                    with col2:
                        if days_left < 0:
                            st.markdown(f"⏰ {days_left} days left")
                        else:
                            st.markdown(f"⏰ {days_left} days left")

                    with col3:
                        if st.button("🗑️", key=f"del_{item_id}"):
                            delete_pantry_item(item_id)
                            st.rerun()

        st.markdown("### 🧭 Pantry Timeline")

        render_section("🔴 Expired", "#e57373", expired, expanded=False)
        render_section("🔵 Expiring Soon", "#64b5f6", soon, expanded=False)
        render_section("🟢 Fresh", "#81c784", fresh, expanded=False)

    if st.button("⬅ Back"):
        st.session_state.page = "dashboard"

# ==================================================
# ================= ADMIN PANEL ====================
# ==================================================
elif st.session_state.page == "admin" and is_admin():

    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(to bottom, #e6f0d5, #9caf88);
        }
        </style>
        """, 
        unsafe_allow_html=True
    )

    st.markdown("## 🛠 Admin Panel – Categorize New Items")

    st.markdown("---")

    if st.button("📊 Admin Waste Dashboard"):
        st.session_state.page = "admin_waste_dashboard"

    new_items = set()
    for _, name, category, _, _ in get_pantry_items(st.session_state.user_id):
        if category == "Other":
            new_items.add(name.lower())

    new_items = set(get_all_other_items())
    for _, name, category, _, _ in sum(
        [get_pantry_items(uid) for uid in [st.session_state.user_id]], []
    ):
        if category == "Other":
            new_items.add(name.lower())

    if not new_items:
        st.success("No new uncategorized items 🎉")

    for item in new_items:
        col1, col2 = st.columns(2)
        with col1:
            st.write(item)
        with col2:
            new_cat = st.selectbox(
                "Assign Category",
                ALL_CATEGORIES,
                key=item
            )
        if st.button(f"Save {item}"):
        # 1️⃣ Update CSV
            item_lower=item.strip().lower()
            food_df.loc[len(food_df)] = [item_lower, new_cat]
            food_df.to_csv("food_categories.csv", index=False)

        # 2️⃣ Update in-memory dictionary so future users see it
            food_dict[item_lower] = new_cat

        # 3️⃣ Update existing pantry items for all users
            from database import update_pantry_category
            update_pantry_category(item_lower, new_cat)

            st.success(f"{item} saved as {new_cat}")
            st.rerun()

    if st.button("⬅ Back"):
        st.session_state.page = "dashboard"

# ==================================================
# ================= EXPIRY ALERTS ==================
# ==================================================
elif st.session_state.page == "expiry_alerts":

    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(to bottom, #e6f0d5, #9caf88);
        }
        </style>
        """, 
        unsafe_allow_html=True
    )

    st.markdown("## ⏰ Expiry Alerts")

    items = get_pantry_items(st.session_state.user_id)

    if not items:
        st.info("No pantry items found.")
    else:
        for _, name, category, quantity, expiry in items:
            status, emoji, days_left = get_expiry_status(expiry)

            if status == "Expired":
                # Use expander with the entire alert text as title
                expander_title = f'<span style="color: red; font-weight: bold;">{emoji} {name} expired on {expiry}</span>'
                with st.expander(f"{emoji} {name} expired on {expiry}", expanded=False):
                    advice = get_expiry_advice(name.lower(), category)

                    if advice["can_store"]:
                        st.success("✅ This item can still be stored safely")
                    else:
                        st.error("❌ This item should not be stored further")

                    st.write(advice["message"])
                    for tip in advice["tips"]:
                        st.write(f"• {tip}")

            elif status == "Expiring Soon":
                st.warning(f"{emoji} **{name}** expires in {days_left} days")
            else:
                st.success(f"{emoji} **{name}** is fresh")

    if st.button("⬅ Back"):
        st.session_state.page = "dashboard"

# ==================================================
# ================= RECIPES PAGE ===================
# ==================================================

elif st.session_state.page == "recipes":

    st.markdown("## 🍲 Recipe Generator")

    pantry_items = get_pantry_items(st.session_state.user_id)
    pantry_names = [item[1] for item in pantry_items]

    selected = st.multiselect("Select from pantry", pantry_names)

    extra = st.text_input("Add extra ingredients (comma separated)")

    extra_list = []
    if extra:
        extra_list = [i.strip().lower() for i in extra.split(",")]

    ingredients = list(set(selected + extra_list))

    if st.button("Generate Recipes"):

        if len(ingredients) < 2:
            st.warning("⚠️ Add at least 2 ingredients")
        else:
            results = smart_match_recipes(ingredients)

            if results:
                st.success("🍽 Suggested Recipes")

                for r in results:
                    missing = ", ".join(r["missing"]) if r["missing"] else "None"

                    st.markdown(f"""
                    <div style="background:white;padding:15px;border-radius:10px;margin-bottom:10px;">
                        <b>{r['name']}</b><br>
                        {r['steps']}<br>
                        <small>⚠ Missing: {missing}</small>
                    </div>
                    """, unsafe_allow_html=True)

                if AI_AVAILABLE:
                    if st.button("✨ Improve with AI"):
                        with st.spinner("Enhancing..."):
                            ai_text = ai_enhance_recipe(tuple(sorted(ingredients)))
                            st.info(ai_text)

            else:
                st.warning("No recipes found")

    if st.button("⬅ Back"):
        st.session_state.page = "dashboard"

# ==================================================
# ================= PROFILE PAGE ===================
# ==================================================
elif st.session_state.page == "profile":

    import os
    from PIL import Image
    import streamlit as st

    # -------------------- PAGE CONFIG --------------------
    st.set_page_config(
        page_title="Zero Waste Smart Grocery Planner",
        layout="wide"
    )

    # -------------------- ADVANCED CSS --------------------
    st.markdown("""
    <style>

/* ================= PAGE BACKGROUND ================= */
    .stApp {
        background: linear-gradient(to bottom, #e6f0d5, #9caf88);
    }

    /* Reduce default padding (fit screen) */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 1.5rem;
        max-width: 100%;
    }

    /* ================= PROFILE IMAGE ================= */
    .profile-img img {
        border-radius: 20px;
        border: 3px solid rgba(255,255,255,0.6);
        margin-top: 12px;
        transition: 0.3s ease;
        max-height: 240px;
        object-fit: cover;
    }

    .profile-img img:hover {
        transform: scale(1.05);
        box-shadow: 0 0 25px rgba(120,100,60,0.4);
    }

    /* ================= HEADINGS ================= */
    h2, h3 {
        color: #3a2f25;
        font-weight: 700;
        margin-bottom: 10px;
    }

    .label {
        color: #5b4a3a;
        font-size: 14px;
        margin-top: 10px;
    }

    /* ================= INPUTS ================= */
    .stTextInput input {
        background: #ffffff;
        color: #3a2f25;
        border-radius: 10px;
        border: 1px solid #d6c8b8;
        height: 42px;
    }

    label {
        color: #5b4a3a !important;
        font-weight: 500;
    }

    /* ================= BUTTONS ================= */
.stButton button {
    background: #ffffff !important;          /* WHITE background */
    color: #3a2f25 !important;               /* Dark text */
    border-radius: 14px;
    border: 1.5px solid #cbb28a;              /* Soft beige border */
    padding: 0.6em 1.8em;
    font-size: 15px;
    font-weight: 600;
    box-shadow: 0 6px 18px rgba(0,0,0,0.12);
    width: 100%;
    transition: all 0.25s ease;
}

/* Hover effect */
.stButton button:hover {
    background: #f9f6f1 !important;           /* Slight off-white */
    box-shadow: 0 10px 26px rgba(0,0,0,0.18);
    transform: translateY(-2px);
}

/* Click effect */
.stButton button:active {
    transform: scale(0.97);
}


    /* ================= FILE UPLOADER ================= */
    [data-testid="stFileUploaderDropzone"] {
        background-color: #fffaf2 !important;
        border-radius: 12px;
        padding: 12px;
    }

    [data-testid="stFileUploaderDropzone"] * {
        color: #3a2f25 !important;
    }

    /* ================= VERTICAL DIVIDER ================= */
    .vertical-divider {
        width: 2px;
        height: 100%;
        background-color: #3a2f25;
        opacity: 0.4;
        margin: auto;
        border-radius: 2px;
    }

    </style>
    """, unsafe_allow_html=True)

    
    # -------------------- USER DATA (SAFE) --------------------
    user = get_user_details(st.session_state.get("user_id"))

    if user is None:
        st.error("Session expired. Please log in again.")
        st.session_state.page = "login"
        st.stop()

    username = user[0]

    if "img_uploaded" not in st.session_state:
        st.session_state.img_uploaded = False

    # -------------------- LAYOUT --------------------
    col_left, col_gap, col_right = st.columns([3.2, 0.4, 5.2])

    # Divider column
    with col_gap:
        st.markdown("<div class='vertical-divider'></div>", unsafe_allow_html=True)

    # -------------------- LEFT PANEL --------------------
    with col_left:
        st.markdown("### 📸 Profile Picture")

        img_path = f"profile_images/{username}.png"

        if os.path.exists(img_path):
            img = Image.open(img_path)
            st.image(img, width=220)
        else:
            st.info("Upload a profile image")

        uploaded_img = st.file_uploader(
            "Upload image",
            type=["png", "jpg", "jpeg"],
            key="profile_upload"
        )

        if uploaded_img and not st.session_state.img_uploaded:
            save_profile_image(username, uploaded_img)
            st.session_state.img_uploaded = True
            st.success("Profile picture updated")

        if not uploaded_img:
            st.session_state.img_uploaded = False

    # -------------------- RIGHT PANEL --------------------
    with col_right:
        st.markdown("### 🧾 Profile Details")

        st.markdown("<div class='label'>Username</div>", unsafe_allow_html=True)
        st.markdown(f"**{username}**")

        email = st.text_input("📧 Email", value=user[1])
        new_password = st.text_input("🔑 New Password", type="password")

        btn1, btn2 = st.columns(2, gap="medium")

        with btn1:
            if st.button("💾 Save Changes"):
                update_user_profile(
                    st.session_state.user_id,
                    email,
                    new_password or None
                )
                st.success("Profile updated!")

        with btn2:
            if st.button("⬅ Back"):
                st.session_state.page = "dashboard"
                st.rerun()
                
# ==================================================
# ================= WASTE DASHBOARD ===================
# ==================================================
elif st.session_state.page == "waste_dashboard":
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(to bottom, #e6f0d5, #9caf88);
        }
        </style>
        """, 
        unsafe_allow_html=True
    )

    st.markdown("## 📊 My Waste Statistics")

    items = get_pantry_items(st.session_state.user_id)

    if not items:
        st.info("No pantry data available.")
    else:
        wasted = 0
        can_store = 0
        expiring_soon = 0
        fresh = 0

        for _, name, category, qty, expiry in items:
            status, _, _ = get_expiry_status(expiry)

            if status == "Expired":
                advice = get_expiry_advice(name.lower(), category)
                if advice["can_store"]:
                    can_store += int(qty)
                else:
                    wasted += int(qty)
            elif status == "Expiring Soon":
                expiring_soon += int(qty)
            else:
                fresh += int(qty)

        total = wasted + can_store + fresh + expiring_soon

        # -------- METRICS --------
        col1, col2, col3, col4 = st.columns(4)
        col1.markdown(f"<h4 style='color:red'>🗑️ Expired</h4><h2>{wasted}</h2>",unsafe_allow_html=True)
        col2.markdown(f"<h4 style='color:orange'>✅ Can Store</h4><h2>{can_store}</h2>",unsafe_allow_html=True)
        col3.markdown(f"<h4 style='color:blue'>⏰ Expiring</h4><h2>{expiring_soon}</h2>",unsafe_allow_html=True)
        col4.markdown(f"<h4 style='color:green'>🟢 Fresh</h4><h2>{fresh}</h2>",unsafe_allow_html=True)

        # -------- PIE CHART --------
        import matplotlib.pyplot as plt

        labels = []
        values = []
        colors = []

        if wasted: labels.append("Expired"); values.append(wasted); colors.append("red")
        if can_store: labels.append("Can Store"); values.append(can_store); colors.append("yellow")
        if expiring_soon: labels.append("Expiring"); values.append(expiring_soon); colors.append("blue")
        if fresh: labels.append("Fresh"); values.append(fresh); colors.append("green")

        fig, ax = plt.subplots()
        ax.pie(values, labels=labels, colors=colors, autopct="%1.1f%%", startangle=90)
        ax.axis("equal")

        st.pyplot(fig)

    if st.button("⬅ Back"):
        st.session_state.page = "dashboard"

# ==================================================
# ============ ADMIN WASTE DASHBOARD ===============
# ==================================================
elif st.session_state.page == "admin_waste_dashboard" and is_admin():

    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(to bottom, #e6f0d5, #9caf88);
        }
        .block-container {
            padding-top: 0.8rem;
            padding-bottom: 0.5rem;
        }
        </style>
        """, 
        unsafe_allow_html=True
    )

    st.markdown("## 📊 Admin Waste Analytics (All Users)")

    # Get pantry items for ALL users
    from database import get_all_pantry_items
    items = get_all_pantry_items()

    if not items:
        st.info("No pantry data available.")
    else:
        wasted = 0
        can_store = 0
        expiring_soon = 0
        fresh = 0

        for _, name, category, qty, expiry, _ in items:
            status, _, _ = get_expiry_status(expiry)

            if status == "Expired":
                advice = get_expiry_advice(name.lower(), category)
                if advice["can_store"]:
                    can_store += int(qty)
                else:
                    wasted += int(qty)
            elif status == "Expiring Soon":
                expiring_soon += int(qty)
            else:
                fresh += int(qty)

        # -------- COLORED METRICS --------
        col1, col2, col3, col4 = st.columns(4)

        col1.markdown(
            f"<h4 style='color:red'>🗑️ Expired</h4><h2>{wasted}</h2>",
            unsafe_allow_html=True
        )

        col2.markdown(
            f"<h4 style='color:orange'>✅ Can Store</h4><h2>{can_store}</h2>",
            unsafe_allow_html=True
        )

        col3.markdown(
            f"<h4 style='color:blue'>⏰ Expiring</h4><h2>{expiring_soon}</h2>",
            unsafe_allow_html=True
        )

        col4.markdown(
            f"<h4 style='color:green'>🟢 Fresh</h4><h2>{fresh}</h2>",
            unsafe_allow_html=True
        )

        # -------- PIE CHART (SAFE) --------
        import matplotlib.pyplot as plt

        labels = []
        values = []
        colors = []

        if wasted:
            labels.append("Expired")
            values.append(wasted)
            colors.append("red")

        if can_store:
            labels.append("Can Store")
            values.append(can_store)
            colors.append("yellow")

        if expiring_soon:
            labels.append("Expiring")
            values.append(expiring_soon)
            colors.append("blue")

        if fresh:
            labels.append("Fresh")
            values.append(fresh)
            colors.append("green")

        if values:  # prevents matplotlib crash
            fig, ax = plt.subplots(figsize=(4,3))
            ax.pie(values, labels=labels, colors=colors,autopct="%1.0f%%", startangle=90)
            ax.axis("equal")
            st.pyplot(fig, use_container_width=False)
        else:
            st.info("No waste data to visualize yet.")

    if st.button("⬅ Back"):
        st.session_state.page = "admin"