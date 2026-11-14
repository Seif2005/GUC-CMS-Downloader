import requests
from requests_ntlm import HttpNtlmAuth
from bs4 import BeautifulSoup
import os
import re
from urllib.parse import urljoin

def download_course_content(session, course_url, base_folder="."):
    """
    Download all 'Download Content' files from the given course_url using the provided session.
    Creates a subfolder named by the course's <h5 class="menu-header-title">.
    """
    resp = session.get(course_url)
    if resp.status_code != 200:
        print(f"[!] Failed to access {course_url} ({resp.status_code})")
        return

    soup = BeautifulSoup(resp.content, 'html.parser')

    # open accordions and print 2nd-column content of their tables
    open_accordions_and_print(soup)

    title_tag = soup.find('h5', class_='menu-header-title')
    course_title = title_tag.get_text(strip=True) if title_tag else "CourseDownloads"
    # Remove brackets and content at the end (e.g., "[Spring 2024]")
    course_title = re.sub(r'\s*\[.*?\]\s*$', '', course_title).strip()
    course_title = re.sub(r'[\\/*?:"<>|]', "", course_title).strip()

    out_dir = os.path.join(base_folder, course_title)
    os.makedirs(out_dir, exist_ok=True)
    print(f"[📁] Downloading into: {out_dir}")

    for dl in soup.find_all('a', string=lambda t: t and t.strip() == 'Download Content'):
        file_href = dl.get('href')
        if not file_href:
            continue
        file_url = urljoin(course_url, file_href)
        name_div = dl.find_parent('div', class_='card-body')
        
        # Extract only bold text from the card-body
        if name_div:
            bold_tag = name_div.find(['strong', 'b'])
            raw_name = bold_tag.get_text(strip=True) if bold_tag else os.path.basename(file_url)
        else:
            raw_name = os.path.basename(file_url)
        
        # Clean up the name
        raw_name = re.sub(r'\s*Download Content\s*', '', raw_name, flags=re.IGNORECASE).strip()
        
        # Extract main title: remove number prefix (e.g., "3 - ") and keep description in parentheses
        match = re.match(r'^\d+\s*-\s*(.+?)(\s*\([^)]+\))?$', raw_name)
        if match:
            name = match.group(1).strip()
            if match.group(2):  # add back the description in parentheses
                name += ' ' + match.group(2).strip()
        else:
            name = raw_name
        
        name = re.sub(r'[\\/*?:"<>|]', "", name)[:100]
        # Determine extension case-insensitively
        ext = (os.path.splitext(file_url)[1] or '').lower() or '.bin'
        # Skip MP4 files by URL extension
        if ext == '.mp4':
            print(f"  [↩] Skipped MP4: {os.path.basename(file_url)}")
            continue
        fname = f"{name}{ext}"
        path = os.path.join(out_dir, fname)
        if os.path.isfile(path):
            print(f"  [↩] Skipped existing file: {fname}")
            continue

        fresp = session.get(file_url)
        if fresp.status_code == 200:
            # Skip MP4 files by content-type just in case
            ct = (fresp.headers.get('Content-Type') or '').lower()
            if 'video/mp4' in ct:
                print(f"  [↩] Skipped MP4 by content-type: {fname}")
                continue
            with open(path, 'wb') as f:
                f.write(fresp.content)
            print(f"  [+] {fname}")
        else:
            print(f"  [!] failed {file_url} ({fresp.status_code})")


def open_accordions_and_print(soup):
	"""
	Find headers whose text starts with 'Season', locate the accordion/table they open,
	and print the text of the 2nd column for each table row.
	"""
	import re as _re

	# find text nodes starting with 'Season' (case-insensitive)
	season_nodes = soup.find_all(string=_re.compile(r'^\s*Season', _re.I))
	seen = set()
	for node in season_nodes:
		header = node.parent
		header_text = node.strip()
		# avoid duplicates if same header text appears multiple times
		if header_text in seen:
			continue
		seen.add(header_text)

		# try to resolve a linked collapse by attributes commonly used by accordions
		target = None
		for attr in ('data-target', 'data-bs-target', 'href', 'aria-controls'):
			val = header.get(attr) if hasattr(header, 'get') else None
			if val and isinstance(val, str) and val.startswith('#'):
				target = val
				break

		table = None
		if target:
			collapse_id = target.lstrip('#')
			collapse = soup.find(id=collapse_id)
			if collapse:
				table = collapse.find('table') or collapse.find_next('table')

		# fallback: nearest following table in the DOM
		if table is None:
			table = header.find_next('table')

		print(f"[Accordion] {header_text}")
		if not table:
			print("  [!] No table found for this accordion")
			continue

		for tr in table.find_all('tr'):
			cells = tr.find_all(['td', 'th'])
			if len(cells) >= 2:
				print("  - " + cells[1].get_text(strip=True))


def submit_view_button(session, button, base_url):
    """
    Submit the form for a 'View Course' input button or follow its onclick/href.
    Returns the response object of the course page or None.
    """
    # try parent form first
    form = button.find_parent('form')
    if form:
        action = form.get('action') or base_url
        method = (form.get('method') or 'post').lower()
        target_url = urljoin(base_url, action)

        data = {}
        for inp in form.find_all('input'):
            name = inp.get('name')
            if not name:
                continue
            typ = (inp.get('type') or 'text').lower()
            if typ in ('submit','button'):
                # only include the clicked button's name/value
                if inp is button:
                    data[name] = inp.get('value','')
            else:
                data[name] = inp.get('value','')

        # fallback: if clicked button has name but wasn't included, add it
        if getattr(button, 'get', None):
            bname = button.get('name')
            if bname and bname not in data:
                data[bname] = button.get('value','')

        try:
            if method == 'get':
                return session.get(target_url, params=data)
            else:
                return session.post(target_url, data=data)
        except Exception as e:
            print(f"[!] form submit error: {e}")
            return None

    # no form -> try onclick with JS redirect like location.href='...'
    onclick = button.get('onclick') or ''
    m = re.search(r"(?:location\.href|window\.location|document\.location)\s*=\s*['\"]([^'\"]+)['\"]", onclick)
    if m:
        url = urljoin(base_url, m.group(1))
        return session.get(url)

    # try value containing a URL
    val = button.get('value') or ''
    if val.startswith('http'):
        return session.get(val)

    return None


def extract_course_name_from_button(btn):
    """
    Heuristic to find a course title related to a 'View Course' input button.
    Looks in the button's form/container for header-like elements, then falls back
    to previous siblings.
    """
    container = btn.find_parent('form') or btn.find_parent('tr') or btn.find_parent('div') or btn
    for tag in ['h1','h2','h3','h4','h5','h6','strong','label','a','span','div']:
        for el in container.find_all(tag):
            txt = el.get_text(strip=True)
            if not txt or len(txt) < 3:
                continue
            cls = ' '.join(el.get('class') or [])
            if tag.startswith('h') or any(k in cls.lower() for k in ('course','title','menu-header','course-title')) or (len(txt) <= 200):
                return txt
    prev = btn.previous_sibling
    while prev:
        if getattr(prev, 'get_text', None):
            txt = prev.get_text(strip=True)
            if txt:
                return txt
        prev = prev.previous_sibling
    return "Unknown Course"


def main():
    import getpass
    USER = input("Enter GUC Username: ").strip()
    PWD  = getpass.getpass("Enter GUC Password: ")
    ALL_URL = 'https://cms.guc.edu.eg/apps/student/ViewAllCourseStn'

    session = requests.Session()
    session.auth = HttpNtlmAuth(USER, PWD)

    resp = session.get(ALL_URL)
    if resp.status_code != 200:
        print(f"[!] Couldn’t open course list: {resp.status_code}")
        return

    soup = BeautifulSoup(resp.content, 'html.parser')
    view_buttons = soup.find_all(
        'input',
        {'type': 'submit', 'value': 'View Course'}
    )

    if not view_buttons:
        print("[!] No 'View Course' buttons found.")
        return

    course_names = []
    for btn in view_buttons:
        name = extract_course_name_from_button(btn)
        course_names.append(name)

    # deduplicate while preserving order
    seen = set()
    unique = []
    for n in course_names:
        if n not in seen:
            seen.add(n)
            unique.append(n)

    print(f"[ℹ] Found {len(unique)} courses with 'View Course' buttons:")
    for idx, name in enumerate(unique, start=1):
        print(f"  {idx}. {name}")

    print(f"[ℹ] Found {len(view_buttons)} 'View Course' buttons. Processing each...")

    for idx, btn in enumerate(view_buttons, start=1):
        print(f"[{idx}/{len(view_buttons)}] Submitting view button...")
        r = submit_view_button(session, btn, ALL_URL)
        if r and r.status_code == 200:
            # use resulting page URL (may be redirect) for downloads
            course_page_url = r.url
            download_course_content(session, course_page_url, base_folder="downloads")
        else:
            print(f"  [!] Failed to open course page for button #{idx}")


if __name__ == "__main__":
    main()
