import ast
import operator as op
import streamlit as st

# Page Configuration
st.set_page_config(page_title="Modern Calculator", page_icon="🧮", layout="centered")

# Custom CSS for a sleek, modern calculator UI
st.markdown(
    """
    <style>
    /* Main background */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        color: #f8fafc;
    }

    /* Calculator Display Screen */
    .calc-display {
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 16px;
        padding: 20px 24px;
        margin-bottom: 18px;
        text-align: right;
        box-shadow: inset 0 4px 10px rgba(0, 0, 0, 0.4), 0 8px 24px rgba(0, 0, 0, 0.25);
        font-family: 'Courier New', Courier, monospace;
    }

    .calc-expression {
        color: #94a3b8;
        font-size: 1.1rem;
        min-height: 24px;
        margin-bottom: 6px;
        word-wrap: break-word;
    }

    .calc-result {
        color: #38bdf8;
        font-size: 2.6rem;
        font-weight: 700;
        letter-spacing: 1px;
        word-wrap: break-word;
    }

    /* Button Styling */
    div.stButton > button {
        width: 100%;
        height: 62px;
        border-radius: 14px;
        font-size: 1.35rem;
        font-weight: 600;
        border: 1px solid rgba(255, 255, 255, 0.08);
        background: rgba(30, 41, 59, 0.9);
        color: #f1f5f9;
        transition: all 0.15s ease-in-out;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
    }

    div.stButton > button:hover {
        background: rgba(51, 65, 85, 1);
        border-color: #38bdf8;
        color: #38bdf8;
        transform: translateY(-2px);
    }

    div.stButton > button:active {
        transform: translateY(1px);
    }

    /* Primary button (=) highlight */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #0284c7 0%, #38bdf8 100%);
        color: #0f172a;
        border: none;
        font-weight: 800;
    }

    div.stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #38bdf8 0%, #7dd3fc 100%);
        color: #0f172a;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Safe math evaluator (avoids unsafe eval)
OPERATORS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
    ast.USub: op.neg,
}


def safe_eval(expr: str):
    def _eval(node):
        if isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.BinOp):
            return OPERATORS[type(node.op)](_eval(node.left), _eval(node.right))
        elif isinstance(node, ast.UnaryOp):
            return OPERATORS[type(node.op)](_eval(node.operand))
        else:
            raise TypeError(node)

    # Replace visual symbols with Python math operators
    clean_expr = expr.replace("×", "*").replace("÷", "/").replace("^", "**")
    return _eval(ast.parse(clean_expr, mode="eval").body)


# Initialize Session State
if "expression" not in st.session_state:
    st.session_state.expression = ""
if "display_result" not in st.session_state:
    st.session_state.display_result = "0"
if "history" not in st.session_state:
    st.session_state.history = []


# Button Handlers
def append_char(char: str):
    if st.session_state.display_result == "Error":
        st.session_state.expression = ""
        st.session_state.display_result = "0"
    st.session_state.expression += str(char)


def clear_all():
    st.session_state.expression = ""
    st.session_state.display_result = "0"


def backspace():
    st.session_state.expression = st.session_state.expression[:-1]


def calculate():
    expr = st.session_state.expression
    if not expr:
        return
    try:
        res = safe_eval(expr)
        # Format clean integers vs floats
        if isinstance(res, float) and res.is_integer():
            res = int(res)
        elif isinstance(res, float):
            res = round(res, 8)
        st.session_state.display_result = str(res)
        st.session_state.history.insert(0, f"{expr} = {res}")
        st.session_state.expression = str(res)
    except ZeroDivisionError:
        st.session_state.display_result = "Error"
        st.session_state.expression = ""
    except Exception:
        st.session_state.display_result = "Error"
        st.session_state.expression = ""


# App Header
st.markdown(
    "<h2 style='text-align: center; margin-bottom: 10px;'>🧮 GlassCalc</h2>",
    unsafe_allow_html=True,
)

# Display Screen
expr_text = st.session_state.expression if st.session_state.expression else " "
st.markdown(
    f"""
    <div class="calc-display">
        <div class="calc-expression">{expr_text}</div>
        <div class="calc-result">{st.session_state.display_result}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Keypad Layout
buttons = [
    ["C", "⌫", "%", "÷"],
    ["7", "8", "9", "×"],
    ["4", "5", "6", "-"],
    ["1", "2", "3", "+"],
    ["^", "0", ".", "="],
]

for row in buttons:
    cols = st.columns(4)
    for idx, label in enumerate(row):
        with cols[idx]:
            if label == "C":
                st.button(label, key=f"btn_{label}", on_click=clear_all)
            elif label == "⌫":
                st.button(label, key=f"btn_{label}", on_click=backspace)
            elif label == "=":
                st.button(label, key=f"btn_{label}", type="primary", on_click=calculate)
            else:
                st.button(label, key=f"btn_{label}", on_click=append_char, args=(label,))

# Sidebar for Calculation History
with st.sidebar:
    st.header("📜 History")
    if st.session_state.history:
        if st.button("Clear History"):
            st.session_state.history = []
            st.rerun()
        for item in st.session_state.history[:15]:
            st.code(item, language=None)
    else:
        st.caption("No calculations yet.")