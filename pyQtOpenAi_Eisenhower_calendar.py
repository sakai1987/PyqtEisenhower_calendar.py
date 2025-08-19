import sys, json, os
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QGridLayout,
    QLabel, QPushButton, QCalendarWidget, QInputDialog, QMessageBox,
    QTextEdit, QDialog, QFormLayout, QLineEdit, QCheckBox
)
from PyQt5.QtCore import QDate

# Optional: OpenAI integration
try:
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY")) if os.getenv("OPENAI_API_KEY") else None
except ImportError:
    client = None

DATA_FILE = "tasks.json"

# ---------------------- Data Handling ----------------------

def load_tasks():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

def save_tasks(tasks):
    with open(DATA_FILE, "w") as f:
        json.dump(tasks, f, indent=2)

# ---------------------- AI Classification ----------------------

def classify_with_ai(title, desc):
    if not client:
        return None
    prompt = f"""
    Classify this task into one Eisenhower quadrant:
    - Q1: Urgent & Important
    - Q2: Not Urgent & Important
    - Q3: Urgent & Not Important
    - Q4: Not Urgent & Not Important

    Task: {title} - {desc}
    Only reply with Q1, Q2, Q3, or Q4.
    """
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}]
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        print("AI classification failed:", e)
        return None

# ---------------------- Task Dialog ----------------------

class TaskDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Task")
        self.title_edit = QLineEdit()
        self.desc_edit = QTextEdit()
        self.urgent_cb = QCheckBox("Urgent")
        self.important_cb = QCheckBox("Important")

        form = QFormLayout()
        form.addRow("Title", self.title_edit)
        form.addRow("Description", self.desc_edit)

        if not client:  # Only show checkboxes if AI is not enabled
            form.addRow(self.urgent_cb)
            form.addRow(self.important_cb)

        add_btn = QPushButton("Add")
        add_btn.clicked.connect(self.accept)
        form.addRow(add_btn)

        self.setLayout(form)

    def get_data(self):
        return self.title_edit.text(), self.desc_edit.toPlainText(), self.urgent_cb.isChecked(), self.important_cb.isChecked()

# ---------------------- Main App ----------------------

class EisenhowerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Eisenhower Calendar")
        self.resize(900, 600)

        self.tasks = load_tasks()

        self.central = QWidget()
        self.setCentralWidget(self.central)
        layout = QVBoxLayout(self.central)

        # Calendar
        self.calendar = QCalendarWidget()
        self.calendar.selectionChanged.connect(self.refresh_tasks)
        layout.addWidget(self.calendar)

        # Quadrant grid
        self.grid = QGridLayout()
        layout.addLayout(self.grid)

        self.refresh_tasks()

    def refresh_tasks(self):
        # Clear grid
        for i in reversed(range(self.grid.count())):
            widget = self.grid.itemAt(i).widget()
            if widget:
                widget.deleteLater()

        date_str = self.calendar.selectedDate().toString("yyyy-MM-dd")
        day_tasks = self.tasks.get(date_str, {"Q1": [], "Q2": [], "Q3": [], "Q4": []})

        quadrants = {
            "Q1": "Urgent & Important (Do First)",
            "Q2": "Not Urgent & Important (Schedule)",
            "Q3": "Urgent & Not Important (Delegate)",
            "Q4": "Not Urgent & Not Important (Eliminate)",
        }

        positions = {"Q1": (0, 0), "Q2": (0, 1), "Q3": (1, 0), "Q4": (1, 1)}

        for q, label in quadrants.items():
            cell = QVBoxLayout()
            cell.addWidget(QLabel(f"<b>{label}</b>"))

            for t in day_tasks.get(q, []):
                cell.addWidget(QLabel(f"- {t['title']}: {t['desc']}"))

            add_btn = QPushButton("+ Add Task")
            add_btn.clicked.connect(lambda _, quadrant=q: self.add_task(quadrant))
            cell.addWidget(add_btn)

            container = QWidget()
            container.setLayout(cell)
            self.grid.addWidget(container, *positions[q])

    def add_task(self, quadrant):
        dialog = TaskDialog(self)
        if dialog.exec_():
            title, desc, urgent, important = dialog.get_data()

            if not title.strip():
                QMessageBox.warning(self, "Error", "Task must have a title.")
                return

            date_str = self.calendar.selectedDate().toString("yyyy-MM-dd")
            if date_str not in self.tasks:
                self.tasks[date_str] = {"Q1": [], "Q2": [], "Q3": [], "Q4": []}

            # Use AI if available, else manual checkboxes
            if client:
                q = classify_with_ai(title, desc)
                if q not in ["Q1", "Q2", "Q3", "Q4"]:
                    q = quadrant
            else:
                if urgent and important:
                    q = "Q1"
                elif not urgent and important:
                    q = "Q2"
                elif urgent and not important:
                    q = "Q3"
                else:
                    q = "Q4"

            self.tasks[date_str][q].append({"title": title, "desc": desc})
            save_tasks(self.tasks)
            self.refresh_tasks()

# ---------------------- Run ----------------------

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = EisenhowerApp()
    window.show()
    sys.exit(app.exec_())
