import os
import base64
import json
import subprocess

# Configuration
REPO_OWNER = "georgeAA03"
REPO_NAME = "DCSN200-Project"
PROJECT_DIR = r"D:\DCSN200_Project\project_dcsn"

# Files to exclude
EXCLUDE_DIRS = {'.git', '__pycache__', '.pytest_cache', '.streamlit', '.venv', '.pytest_cache', '.github'}
EXCLUDE_FILES = {'.gitignore', '.DS_Store', 'list_files.py', 'fix_width.py', 'push_to_github.py'}

def get_all_files():
    """Get all files to commit"""
    files = []
    for root, dirs, files in os.walk('.'):
        # Skip excluded directories
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in {'__pycache__', '.pytest_cache', '.streamlit', '.venv', '.github', '.pytest_cache'}]
        
        for f in files:
            if not f.endswith('.pyc') and not f.startswith('.') and f not in EXCLUDE_FILES:
                rel_path = os.path.relpath(os.path.join(root, f), '.')
                files.append(rel_path)
    return files

def read_file_base64(filepath):
    """Read file and return base64 encoded content"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        return base64.b64encode(content.encode('utf-8')).decode('ascii')
    except UnicodeDecodeError:
        # Binary file - read as binary
        with open(filepath, 'rb') as f:
            content = f.read()
        return base64.b64encode(content).decode('ascii')

def main():
    os.chdir(PROJECT_DIR)
    files = get_all_files()
    print(f"Found {len(files)} files to commit")
    
    # Prepare operations for GITHUB_COMMIT_MULTIPLE_FILES
    operations = []
    for filepath in files:
        try:
            content_b64 = read_file_base64(filepath)
            operations.append({
                "path": filepath,
                "content": content_b64,
                "encoding": "base64"
            })
        except Exception as e:
            print(f"Error reading {filepath}: {e}")
    
    print(f"Prepared {len(operations)} files for commit")
    
    # Write operations to JSON file for debugging
    with open('github_commit_payload.json', 'w') as f:
        json.dump({"owner": "georgeAA03", "repo": "DCSN200-Project", "branch": "main", "message": "Initial commit: DCSN 200 Project - Digital Twin & Staffing Tool", "operations": operations}, f, indent=2)
    
    print(f"Payload written to github_commit_payload.json")
    print(f"Total operations: {len(operations)}")
    
    # Print first few operations for verification
    for i, op in enumerate(operations[:3]):
        print(f"  {i}: {op['path']} ({len(op['content'])} chars base64)")

if __name__ == "__main__":
    main()