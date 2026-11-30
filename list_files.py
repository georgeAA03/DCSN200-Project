import os

files = []
for root, dirs, files in os.walk('D:\\DCSN200_Project\\project_dcsn'):
    dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['__pycache__', '.pytest_cache', '.streamlit', '.venv', '.pytest_cache']]
    for f in files:
        if not f.endswith('.pyc') and not f.startswith('.'):
            rel = os.path.relpath(os.path.join(root, f), 'D:\\DCSN200_Project\\project_dcsn')
            print(rel)

print(f"Total files: {len(files)}")