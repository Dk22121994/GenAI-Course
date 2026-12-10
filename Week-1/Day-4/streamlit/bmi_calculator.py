import streamlit as st

st.title("BMI Calculator")
st.write("This application calculates your Body Mass Index (BMI) based on your weight and height.")


weight = st.number_input("Enter your weight in kilograms:", min_value=1.0, max_value=500.0, value=70.0)
height = st.number_input("Enter your height in meters:", min_value=0.5, max_value=3.0, value=1.75)

if st.button("Calculate BMI"):
    bmi = weight / (height ** 2)
    st.write(f"Your BMI is:", round(bmi, 2))

    if bmi < 18.5:
        st.success("You are underweight.")
    elif 18.5 <= bmi < 24.9:
        st.info("You have a normal weight.")
    elif 25 <= bmi < 29.9:
        st.warning("You are overweight.")
    else:
        st.error("You are obese.")