def calculate_grade(mark: float) -> str:
    if mark >= 90:
        return "A"
    if mark >= 80:
        return "B"
    if mark >= 70:
        return "C"
    if mark >= 60:
        return "D"
    return "E"


def prompt_name(records: list[dict[str, object]]) -> str | None:
    while True:
        name = input("Enter student name: ").strip()
        if not name:
            print("Error: Name cannot be empty.")
            continue

        existing = [
            r for r in records if str(r["name"]).lower() == name.lower()
        ]
        if existing:
            print(
                f"Notice: {len(existing)} student(s) named '{name}' already exist "
                f"(IDs: {', '.join(str(r['id']) for r in existing)})."
            )
            confirm = input("Add as another student anyway? (y/n): ").strip().lower()
            if confirm != "y":
                print("Cancelled adding duplicate student.")
                return None

        return name


def prompt_mark() -> float:
    while True:
        raw_mark = input("Enter mark (0-100): ").strip()
        try:
            mark = float(raw_mark)
        except ValueError:
            print("Error: Please enter a numeric mark (e.g., 85 or 72.5).")
            continue

        if 0 <= mark <= 100:
            return mark

        print("Error: Mark must be between 0 and 100 inclusive.")


def format_mark(mark: float) -> str:
    return f"{mark:.2f}".rstrip("0").rstrip(".")


def print_report(records: list[dict[str, object]]) -> None:
    if not records:
        print("\nNo student records yet. Choose 'add' to enter marks.")
        return

    id_width = max(len("ID"), *(len(str(r["id"])) for r in records))
    name_width = max(len("Name"), *(len(str(r["name"])) for r in records))
    mark_width = max(
        len("Mark"), *(len(format_mark(float(r["mark"]))) for r in records)
    )
    grade_width = len("Grade")

    header = (
        f"{'ID':>{id_width}} | "
        f"{'Name':<{name_width}} | "
        f"{'Mark':>{mark_width}} | "
        f"{'Grade':^{grade_width}}"
    )
    separator = "-" * len(header)

    print("\n" + header)
    print(separator)

    marks: list[float] = []
    for row in records:
        mark = float(row["mark"])
        marks.append(mark)
        print(
            f"{str(row['id']):>{id_width}} | "
            f"{str(row['name']):<{name_width}} | "
            f"{format_mark(mark):>{mark_width}} | "
            f"{str(row['grade']):^{grade_width}}"
        )

    average = sum(marks) / len(marks)
    highest = max(marks)
    lowest = min(marks)

    print(separator)
    print(f"Students : {len(marks)}")
    print(f"Average  : {average:.2f}")
    print(f"Highest  : {format_mark(highest)}")
    print(f"Lowest   : {format_mark(lowest)}")


def main() -> None:
    records: list[dict[str, object]] = []
    next_id = 1
    print("Student Grade Manager")

    while True:
        print("\nMenu: [add] Add student | [show] Show report | [quit] Exit")
        choice = input("Choose an option: ").strip().lower()

        if choice == "add":
            name = prompt_name(records)
            if name is None:
                continue
            mark = prompt_mark()
            grade = calculate_grade(mark)
            records.append(
                {"id": next_id, "name": name, "mark": mark, "grade": grade}
            )
            print(
                f"Added [ID {next_id}] {name} with mark {format_mark(mark)} -> Grade {grade}"
            )
            next_id += 1
        elif choice == "show":
            print_report(records)
        elif choice == "quit":
            print("Exiting Student Grade Manager. Goodbye!")
            break
        else:
            print("Error: Unknown option. Type 'add', 'show', or 'quit'.")


if __name__ == "__main__":
    main()