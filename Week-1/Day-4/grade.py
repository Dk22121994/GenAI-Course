import fastapi
from fastapi import FastAPI

app = FastAPI()

@app.get("/{id}")
def get_grade(id: int):
    # Simulated grade data for demonstration purposes
    grades = {
        1: {"name": "Alice", "grade": "A"},
        2: {"name": "Bob", "grade": "B"},
        3: {"name": "Charlie", "grade": "C"},
    }
    
    if id in grades:
        return grades[id]
    else:
        return {"error": "Grade not found for the given ID."}