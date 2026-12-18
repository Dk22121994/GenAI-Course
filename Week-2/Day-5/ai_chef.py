import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import List

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.chat_history import InMemoryChatMessageHistory

load_dotenv()

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="ChefAI | Smart Kitchen Assistant",
    page_icon="👨‍🍳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- CUSTOM CSS FOR POLISHED UX ---
st.markdown("""
    <style>
    .block-container { padding-top: 2rem; }
    .stButton>button { width: 100%; border-radius: 8px; font-weight: 600; }
    .recipe-card {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e9ecef;
        margin-bottom: 1rem;
    }
    </style>
""", unsafe_allow_html=True)


# --- 1. STRUCTURED OUTPUT SCHEMA FOR RECIPE ---
class Recipe(BaseModel):
    title: str = Field(description="Catchy, appetizing recipe title")
    tagline: str = Field(description="Short one-sentence description")
    prep_time: str = Field(description="e.g., 10 mins")
    cook_time: str = Field(description="e.g., 15 mins")
    calories: str = Field(description="Estimated calories per serving, e.g., 450 kcal / serving")
    missing_optional: List[str] = Field(description="1 to 3 optional nice-to-have upgrades or garnishes")
    ingredients: List[str] = Field(description="Full list of ingredients with exact quantities")
    steps: List[str] = Field(description="Clear, numbered-ready cooking steps")


# --- 2. CACHED LANGCHAIN CHAINS ---
@st.cache_resource
def get_chains():
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

    # Chain A: Structured Recipe Generator
    recipe_prompt = ChatPromptTemplate.from_messages([
        ("system", "You are ChefAI, an expert chef. Create one delicious, realistic recipe strictly respecting the user's ingredients, cuisine, dietary preferences, max cooking time, servings, and skill level."),
        ("human", (
            "Ingredients available: {ingredients}\n"
            "Cuisine vibe: {cuisine}\n"
            "Dietary preferences: {dietary}\n"
            "Max total time: {max_time} mins\n"
            "Servings: {servings}\n"
            "Skill level: {skill_level}"
        ))
    ])
    recipe_chain = recipe_prompt | llm.with_structured_output(Recipe)

    # Chain B: Streaming Sous-Chef Chat with Memory
    chat_prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are ChefAI, a helpful sous-chef answering questions about this exact recipe:\n"
            "Title: {recipe_title}\n"
            "Ingredients: {recipe_ingredients}\n"
            "Steps: {recipe_steps}\n\n"
            "Give concise, practical cooking advice, substitutions, or pairing tips."
        )),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}")
    ])
    chat_chain = chat_prompt | llm | StrOutputParser()

    return recipe_chain, chat_chain


recipe_chain, chat_chain = get_chains()

# --- SESSION STATE INITIALIZATION ---
if "recipe_generated" not in st.session_state:
    st.session_state.recipe_generated = False
if "current_step" not in st.session_state:
    st.session_state.current_step = 0
if "memory" not in st.session_state:
    st.session_state.memory = InMemoryChatMessageHistory()

memory = st.session_state.memory

# --- SIDEBAR: PANTRY & PREFERENCES ---
with st.sidebar:
    st.title("🥗 Pantry & Constraints")
    st.caption("Tell ChefAI what you have on hand.")

    ingredients = st.text_area(
        "Available Ingredients",
        placeholder="e.g., chicken breast, garlic, spinach, heavy cream, lemon, pasta...",
        height=110
    )

    uploaded_img = st.file_uploader(
        "Or snap your fridge / pantry",
        type=["jpg", "jpeg", "png"],
        help="Upload a photo to auto-detect ingredients"
    )

    st.divider()

    cuisine = st.selectbox(
        "Cuisine Vibe",
        ["Anything", "Indian", "Italian", "Asian Fusion", "Mediterranean", "Mexican", "Quick Comfort Food"]
    )

    dietary = st.multiselect(
        "Dietary Preferences",
        ["Vegetarian", "Vegan", "Gluten-Free", "High-Protein", "Keto / Low-Carb", "Dairy-Free"]
    )

    col_time, col_servings = st.columns(2)
    with col_time:
        max_time = st.slider("Max Time (mins)", 10, 120, 30, step=5)
    with col_servings:
        servings = st.number_input("Servings", min_value=1, max_value=12, value=2)

    skill_level = st.segmented_control(
        "Skill Level",
        options=["Beginner", "Home Cook", "Pro"],
        default="Home Cook"
    )

    st.divider()
    generate_btn = st.button("✨ Generate Recipe", type="primary")

# --- MAIN AREA ---
st.title("👨‍🍳 ChefAI")
st.markdown("Turn random pantry items into chef-crafted meals.")

if generate_btn:
    if not ingredients and not uploaded_img:
        st.warning("Please enter at least a few ingredients or upload a fridge photo!")
    elif not ingredients and uploaded_img:
        st.info("Image detection isn't wired up yet — please type a few ingredients above for now!")
    else:
        with st.spinner("ChefAI is tasting flavor combinations..."):
            recipe_obj = recipe_chain.invoke({
                "ingredients": ingredients,
                "cuisine": cuisine,
                "dietary": ", ".join(dietary) if dietary else "None",
                "max_time": max_time,
                "servings": servings,
                "skill_level": skill_level or "Home Cook",
            })
            # Convert Pydantic model to dict so all existing UI code works unchanged
            st.session_state.recipe_data = recipe_obj.model_dump()
            st.session_state.recipe_generated = True
            st.session_state.current_step = 0
            memory.clear()  # Fresh chat history for the new recipe

# --- EMPTY / ONBOARDING STATE ---
if not st.session_state.recipe_generated:
    st.info("👈 Add your ingredients in the sidebar and click **Generate Recipe** to start.")

    st.subheader("⚡ Quick Inspiration Prompts")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**🍳 15-Min Breakfast**\n\nEggs, sourdough, avocado, feta")
    with c2:
        st.markdown("**🥘 One-Pot Dinner**\n\nChickpeas, tomatoes, coconut milk, rice")
    with c3:
        st.markdown("**🥗 High-Protein Lunch**\n\nPaneer/Tofu, bell peppers, soy sauce, sesame")

# --- ACTIVE RECIPE & COOKING UX ---
else:
    recipe = st.session_state.recipe_data

    # Header Card
    st.header(recipe["title"])
    st.caption(recipe["tagline"])

    # Key Metrics Row
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("⏱️ Prep Time", recipe["prep_time"])
    m2.metric("🔥 Cook Time", recipe["cook_time"])
    m3.metric("🍽️ Servings", f"{servings} ppl")
    m4.metric("⚡ Nutrition", recipe["calories"])

    st.divider()

    tab_overview, tab_cook, tab_chat = st.tabs([
        "📋 Recipe Overview",
        "👨‍🍳 Step-by-Step Cook Mode",
        "💬 Ask Sous-Chef"
    ])

    # TAB 1: INGREDIENTS & FULL INSTRUCTIONS
    with tab_overview:
        col_ing, col_inst = st.columns([1, 1.6], gap="large")

        with col_ing:
            st.subheader("🛒 Ingredients Checklist")
            for idx, item in enumerate(recipe["ingredients"]):
                st.checkbox(item, key=f"ing_{idx}")

            if recipe["missing_optional"]:
                with st.expander("💡 Nice-to-have upgrades"):
                    for extra in recipe["missing_optional"]:
                        st.write(f"- {extra}")

        with col_inst:
            st.subheader("📖 Instructions")
            for i, step in enumerate(recipe["steps"], 1):
                st.markdown(f"**Step {i}:** {step}")

    # TAB 2: DISTRACTION-FREE COOKING MODE
    with tab_cook:
        steps = recipe["steps"]
        idx = st.session_state.current_step

        st.progress((idx + 1) / len(steps), text=f"Step {idx + 1} of {len(steps)}")

        st.markdown(f"""
        <div class="recipe-card">
            <h3>Step {idx + 1}</h3>
            <p style="font-size: 1.25rem;">{steps[idx]}</p>
        </div>
        """, unsafe_allow_html=True)

        prev_col, next_col = st.columns(2)
        with prev_col:
            if st.button("⬅️ Previous Step", disabled=(idx == 0)):
                st.session_state.current_step -= 1
                st.rerun()
        with next_col:
            if idx < len(steps) - 1:
                if st.button("Next Step ➡️", type="primary"):
                    st.session_state.current_step += 1
                    st.rerun()
            else:
                if st.button("🎉 Finish Cooking!", type="primary"):
                    st.balloons()
                    st.success("Bon Appétit!")

    # TAB 3: CONTEXTUAL SOUS-CHEF Q&A (Live Streaming + Memory)
    with tab_chat:
        st.caption("Need a substitute, wine pairing, or technique tip for this recipe?")
        for msg in memory.messages:
            role = "user" if msg.type == "human" else "assistant"
            with st.chat_message(role):
                st.write(msg.content)

        if prompt := st.chat_input("e.g., What can I use instead of heavy cream?"):
            with st.chat_message("user"):
                st.write(prompt)

            with st.chat_message("assistant"):
                reply = st.write_stream(
                    chat_chain.stream({
                        "input": prompt,
                        "chat_history": memory.messages,
                        "recipe_title": recipe["title"],
                        "recipe_ingredients": "\n".join(recipe["ingredients"]),
                        "recipe_steps": "\n".join(recipe["steps"]),
                    })
                )

            memory.add_user_message(prompt)
            memory.add_ai_message(reply)