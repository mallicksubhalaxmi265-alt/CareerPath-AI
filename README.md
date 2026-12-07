CareerPath AI

CareerPath AI is a web-based job recommendation and application management system developed using Flask and MySQL. It helps users explore job opportunities, view job matches based on their skills, save jobs, and track their applications. The system also includes an admin section for managing job listings, users, and application statuses.

Features

User Features

- User registration and login
- Resume upload and skill analysis
- Job recommendations based on matched and missing skills
- Job search and filtering by role, company, location, and job type
- Job match percentage
- Save jobs and view saved jobs
- Apply for jobs and view applied jobs
- View application status and progress

Admin Features

- Admin dashboard
- View and manage users
- Add and edit job listings
- View applications
- Update application statuses

Technologies Used

- Backend: Python, Flask
- Database: MySQL
- Frontend: HTML, CSS, JavaScript
- Resume Processing: PyMuPDF, Tesseract OCR
- Development Tools: Visual Studio Code, MySQL Workbench

Project Structure

CareerPathAI/
├── app.py
├── templates/
│   ├── ...
├── static/
│   └── style.css
├── uploads/
├── ...
└── README.md

The structure above is representative. Keep the actual files and folders from your project.


1. Install Python Dependencies

Install the packages used by the project:

pip install flask mysql-connector-python pymupdf pytesseract

Install any additional packages imported in "app.py" if required.

2. Configure MySQL

- Start MySQL and open MySQL Workbench.
- Create the database used by the application.
- Create or import the required tables.
- Update the database connection settings in "app.py" to match your local MySQL configuration.

Do not publish database passwords or other secret credentials in the repository.

3. Configure Tesseract OCR

If resume OCR is enabled, install Tesseract OCR and make sure its executable path in "app.py" matches the installation location on your computer.

4. Run the Application

From the project folder, run:

python app.py

Open the local address shown in the terminal, usually:

http://127.0.0.1:5000

Application Workflow

1. A user registers or logs in.
2. The user uploads a resume for skill extraction.
3. CareerPath AI compares the user's skills with job requirements.
4. The user views job matches, missing skills, and match percentages.
5. The user can save jobs or apply for available opportunities.
6. The user can view saved jobs and track application progress.
7. The admin manages job listings and updates application statuses.

Project Purpose

The purpose of CareerPath AI is to make job searching and application tracking more organized by connecting a user's skills with relevant job opportunities. It also provides an administration interface for managing job and application information.

Future Improvements

- Deploy the application to a web server
- Add email notifications for application updates
- Improve resume skill extraction and matching
- Add more advanced job recommendation methods
- Improve security and production configuration

Author

Subhalaxmi Mallick

B.Tech Computer Science Student