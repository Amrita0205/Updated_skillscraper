import sys
import webbrowser
import requests
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QDialog, QPushButton,
    QVBoxLayout, QListWidget, QMessageBox, QScrollBar, QHBoxLayout
)


class ApiForm(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.jobs = []
        self.current_page = 0
        self.isDarkMode = False
        self.last_query = None

    def initUI(self):
        layout = QVBoxLayout()

        # Theme Toggle Button
        self.theme_toggle_button = QPushButton('Toggle Theme', self)
        self.theme_toggle_button.setFixedSize(120, 40)
        self.theme_toggle_button.clicked.connect(self.toggleTheme)

        header_layout = QHBoxLayout()
        header_layout.addWidget(self.theme_toggle_button)
        header_layout.addStretch()

        # Role
        self.role_label = QLabel('Enter Role:')
        self.role_field = QLineEdit(self)
        
        # Location
        self.location_label = QLabel('Enter Location(s): (e.g. India, USA, Remote)')
        self.location_field = QLineEdit(self)

        # Submit Button
        self.submit_button = QPushButton('Submit', self)
        self.submit_button.clicked.connect(self.callApi)

        # Job list
        self.result_list = QListWidget(self)
        self.result_list.itemClicked.connect(self.handleItemClick)
        self.result_list.verticalScrollBar().valueChanged.connect(self.checkScrollPosition)

        layout.addLayout(header_layout)
        layout.addWidget(self.role_label)
        layout.addWidget(self.role_field)
        layout.addWidget(self.location_label)
        layout.addWidget(self.location_field)
        layout.addWidget(self.submit_button)
        layout.addWidget(self.result_list)

        self.setLayout(layout)
        self.setWindowTitle('Job Finder')
        self.setLightMode()

    # ---------- THEME STYLES ----------
    def setLightMode(self):
        self.setStyleSheet("""
            QWidget { background-color: #f4f4f4; font-family: Arial; }
            QLabel { color: #333; margin-bottom: 5px; }
            QLineEdit {
                padding: 8px; font-size: 14px;
                border: 2px solid #ccc; border-radius: 5px; margin-bottom: 10px;
            }
            QPushButton {
                background-color: #007BFF; color: white;
                padding: 10px; border-radius: 5px; border: none;
            }
            QPushButton:hover { background-color: #0056b3; }
            QListWidget {
                padding: 10px; border: 2px solid #ccc;
                border-radius: 5px; background-color: #fff;
            }
            QListWidget::item { padding: 8px; }
            QListWidget::item:selected { background-color: #007BFF; color: white; }
        """)

    def setDarkMode(self):
        self.setStyleSheet("""
            QWidget { background-color: #1e1e1e; font-family: Arial; }
            QLabel { color: #f4f4f4; margin-bottom: 5px; }
            QLineEdit {
                padding: 8px; font-size: 14px;
                border: 2px solid #555; border-radius: 5px;
                background-color: #333; color: #fff;
            }
            QPushButton {
                background-color: #3a7afe; color: white;
                padding: 10px; border-radius: 5px; border: none;
            }
            QPushButton:hover { background-color: #295bc7; }
            QListWidget {
                padding: 10px; border: 2px solid #555;
                border-radius: 5px; background-color: #2c2c2c; color: #fff;
            }
            QListWidget::item { padding: 8px; }
            QListWidget::item:selected { background-color: #3a7afe; color: white; }
        """)

    def toggleTheme(self):
        self.isDarkMode = not self.isDarkMode
        if self.isDarkMode:
            self.setDarkMode()
        else:
            self.setLightMode()

    # ---------- API CALL ----------
    def callApi(self, next_page=False):
        role = self.role_field.text().strip()
        location = self.location_field.text().strip()

        if not role:
            QMessageBox.warning(self, "Input Error", "Please enter a role.")
            return

        # Handle multiple locations
        if not location:
            query_location = ""
        else:
            # Normalize spacing
            query_location = ",".join([loc.strip() for loc in location.split(",") if loc.strip()])

        # Reset if new search
        if not next_page or self.last_query != (role, query_location):
            self.result_list.clear()
            self.jobs = []
            self.current_page = 1
            self.last_query = (role, query_location)
        else:
            self.current_page += 1

        url = f"http://127.0.0.1:8000/api/jobs?role={role}&page={self.current_page}"
        if query_location:
            url += f"&location={query_location}"

        try:
            response = requests.get(url)
            if response.status_code == 200:
                data = response.json()
                new_jobs = data if isinstance(data, list) else []

                if not new_jobs and self.current_page == 1:
                    QMessageBox.information(self, "No Results", "No jobs found for this search.")
                    return

                self.jobs.extend(new_jobs)
                self.displayResults(new_jobs)
            else:
                QMessageBox.warning(self, "API Error", f"Error {response.status_code}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to call API: {str(e)}")

    # ---------- DISPLAY RESULTS ----------
    def displayResults(self, results):
        for item in results:
            job_title = item.get('title', 'Unknown Job')
            job_company = item.get('company', 'Unknown Company')
            job_location = item.get('location', 'Unknown Location')
            self.result_list.addItem(f"{job_title} by {job_company} — {job_location}")

    # ---------- SCROLL HANDLER ----------
    def checkScrollPosition(self):
        scroll_bar = self.result_list.verticalScrollBar()
        if scroll_bar.value() == scroll_bar.maximum():
            self.callApi(next_page=True)

    # ---------- JOB DETAILS ----------
    def handleItemClick(self, item):
        selected_title = item.text().split(" by ")[0]
        for job in self.jobs:
            if job.get('title') == selected_title:
                link = job.get('link')
                if link:
                    self.openDetails(link)
                else:
                    QMessageBox.warning(self, "Error", "No job link available.")
                break

    def openDetails(self, link):
        try:
            response = requests.get(f"http://127.0.0.1:8000/api/jobs/description?url={link}")
            if response.status_code == 200:
                job_details = response.json()
                self.displayJobDetails(job_details)
            else:
                QMessageBox.warning(self, "API Error", f"Error {response.status_code}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to get job details: {str(e)}")

    def displayJobDetails(self, job_details):
        dialog = QDialog(self)
        dialog.setWindowTitle("Job Details")
        layout = QVBoxLayout(dialog)

        skills = job_details.get("skills required", [])
        seniority = job_details.get("seniority level", "N/A")
        employment = job_details.get("employment type", "N/A")
        job_func = job_details.get("job function", "N/A")
        industries = job_details.get("industries", "N/A")
        link = job_details.get("link")

        layout.addWidget(QLabel(f"Skills Required: {', '.join(skills)}"))
        layout.addWidget(QLabel(f"Seniority Level: {seniority}"))
        layout.addWidget(QLabel(f"Employment Type: {employment}"))
        layout.addWidget(QLabel(f"Job Function: {job_func}"))
        layout.addWidget(QLabel(f"Industries: {industries}"))

        buttons = QHBoxLayout()
        apply_btn = QPushButton("Apply")
        apply_btn.clicked.connect(lambda: webbrowser.open(link))
        buttons.addWidget(apply_btn)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dialog.accept)
        buttons.addWidget(close_btn)

        layout.addLayout(buttons)
        dialog.exec_()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    api_form = ApiForm()
    api_form.show()
    sys.exit(app.exec_())
