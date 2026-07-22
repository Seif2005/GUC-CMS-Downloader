# GUC CMS Downloader

A lightweight Python script to automatically download course materials from the German University in Cairo (GUC) Course Management System (CMS).

## Features

- **Automated Login**: Uses NTLM authentication to log in to the GUC CMS.
- **Auto-Discovery**: Automatically finds all courses with "View Course" buttons on your homepage.
- **Organized Downloads**: Creates a separate folder for each course and downloads all related materials inside it.
- **Smart File Naming**: Extracts and cleans the document titles from CMS cards to name the downloaded files appropriately.
- **Skips Video Files**: Automatically skips `.mp4` downloads to save bandwidth and storage.
- **Accordion Table Viewer**: Automatically expands and logs titles/content from "Season" style accordion tables found on course pages.

## Requirements

Before running the script, make sure you have the following installed:
- **Python 3.6** or higher
- The required dependencies in `requirements.txt`:
  - `requests`: Handles HTTP requests.
  - `requests-ntlm`: Handles NTLM authentication.
  - `beautifulsoup4`: Parses HTML pages to extract course information and download links.

## Installation

1. Open your terminal (PowerShell, Command Prompt, or Bash).
2. Navigate to the project directory:
   ```bash
   cd "d:\Programming\Download CMS"
   ```
3. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the script by executing:

```bash
python GUC_CMS_Downloader.py
```

Upon running, the script will:
1. Prompt you to enter your **GUC Username** and **GUC Password**.
2. Log in and discover your registered courses.
3. Automatically visit each course page, printing the contents of accordion tables.
4. Download the files under a new directory named `downloads/` structured by course name.
