
import streamlit as st
import pandas as pd


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Student Grade Manager",
    page_icon="🎓",
    layout="wide"
)


# =====================================================
# GRADING LOGIC
# =====================================================

def calculate_grade(mark: float) -> str:
    if mark >= 90:
        return "A"
    elif mark >= 80:
        return "B"
    elif mark >= 70:
        return "C"
    elif mark >= 60:
        return "D"
    return "E"


def format_mark(mark: float) -> str:
    return f"{mark:.2f}".rstrip("0").rstrip(".")


# =====================================================
# SESSION STATE INITIALIZATION
# =====================================================

if "students" not in st.session_state:
    st.session_state.students = []

if "next_id" not in st.session_state:
    st.session_state.next_id = 1


# =====================================================
# APPLICATION HEADER
# =====================================================

st.title("🎓 Student Grade Manager")
st.caption("Manage student marks, grades and class performance.")

st.divider()


# =====================================================
# ADD STUDENT FORM
# =====================================================

st.subheader("➕ Add Student")

with st.form("student_form", clear_on_submit=True):

    col1, col2 = st.columns(2)

    with col1:
        student_name = st.text_input(
            "Student Name",
            placeholder="Enter student name"
        )

    with col2:
        student_mark = st.number_input(
            "Student Mark",
            min_value=0,
            max_value=100,
            value=0,    
        )

    submitted = st.form_submit_button(
        "Add Student",
        use_container_width=True
    )

    if submitted:

        name = student_name.strip()

        if not name:
            st.error("Student name cannot be empty.")

        else:
            # Check for duplicate names
            duplicates = [
                student
                for student in st.session_state.students
                if student["name"].lower() == name.lower()
            ]

            if duplicates:
                st.warning(
                    f"{len(duplicates)} student(s) named "
                    f"'{name}' already exist."
                )

                st.info(
                    "Duplicate names are allowed. "
                    "The new student will receive a separate ID."
                )

            # Calculate grade
            grade = calculate_grade(student_mark)

            # Create student record
            student = {
                "id": st.session_state.next_id,
                "name": name,
                "mark": student_mark,
                "grade": grade
            }

            # Store record in session state
            st.session_state.students.append(student)

            st.session_state.next_id += 1

            st.success(
                f"Added {name} | "
                f"Mark: {format_mark(student_mark)} | "
                f"Grade: {grade}"
            )


st.divider()


# =====================================================
# CLASS PERFORMANCE METRICS
# =====================================================

st.subheader("📊 Class Performance")

students = st.session_state.students

if students:

    marks = [student["mark"] for student in students]

    average = sum(marks) / len(marks)
    highest = max(marks)
    lowest = min(marks)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Students",
        len(students)
    )

    col2.metric(
        "Class Average",
        f"{average:.2f}"
    )

    col3.metric(
        "Highest Mark",
        format_mark(highest)
    )

    col4.metric(
        "Lowest Mark",
        format_mark(lowest)
    )

else:
    st.info("No student records yet. Add your first student above.")


st.divider()


# =====================================================
# STUDENT RESULTS TABLE
# =====================================================

st.subheader("📋 Student Results")

if students:

    df = pd.DataFrame(students)

    df = df.rename(
        columns={
            "id": "ID",
            "name": "Name",
            "mark": "Mark",
            "grade": "Grade"
        }
    )

    df["Mark"] = df["Mark"].apply(format_mark)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

else:
    st.write("Student results will appear here after adding students.")
