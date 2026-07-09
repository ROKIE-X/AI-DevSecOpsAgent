import os
import sys
from google import genai

def get_code_files():
    """Finds all code files in the current repository while ignoring system files."""
    code_extensions = ('.py', '.js', '.ts', '.go', '.java', '.yaml', '.yml')
    scanned_files = {}
    
    # Walk through all directories in the workspace
    for root, _, files in os.walk('.'):
        # Ignore hidden folders like .git
        if any(ignored in root for ignored in ['.git', '.github', '__pycache__', 'venv']):
            continue
            
        for file in files:
            if file.endswith(code_extensions) and file != 'run_agent_scan.py':
                full_path = os.path.join(root, file)
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        scanned_files[full_path] = f.read()
                except Exception as e:
                    print(f"Could not read {full_path}: {e}")
                    
    return scanned_files

def analyze_repository():
    # 1. Fetch the environment token stored securely in GitHub
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("❌ Error: GEMINI_API_KEY environment variable not set.")
        sys.exit(1)

    # 2. Gather files from the project
    files_to_scan = get_code_files()
    if not files_to_scan:
        print("💡 No relevant code files found to scan.")
        return

    # 3. Initialize the free Google GenAI Client
    print("🤖 Initializing AI DevSecOps Agent...")
    client = genai.Client(api_key=api_key)
    
    # 4. Construct a strict prompt containing all the target source code
    code_payload = ""
    for path, content in files_to_scan.items():
        code_payload += f"\n--- FILE: {path} ---\n{content}\n"

    system_instruction = (
        "You are an elite DevSecOps and Compliance automation agent. Your job is to audit "
        "the provided codebase for security vulnerabilities (like hardcoded secrets, SQL injection, "
        "XSS, improper authorization) and core compliance violations (SOC2, ISO 27001 baseline benchmarks)."
    )

    prompt = f"""
    Analyze the following project code files carefully:

    {code_payload}

    Provide your audit in clear Markdown format using these exact sections:
    1. 🚨 **Critical Vulnerabilities Summary** (State what is broken and which file it's in)
    2. 🛡️ **Compliance Risks** (E.g. OWASP top 10 flaws, missing encryption, exposed credentials)
    3. 🔧 **Fix Recommendations** (Provide exact code fixes or safe alternatives)
    
    If the code is fully secure, respond with: '✅ Base code successfully passes security standards. No issues detected.'
    """

    print(f"🔍 Scanning {len(files_to_scan)} files using Gemini...")
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config={'system_instruction': system_instruction}
        )
        
        print("\n=== 🛠️ SECURITY AUDIT REPORT ===")
        print(response.text)
        print("================================\n")
        
    except Exception as e:
        print(f"❌ API Request failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    analyze_repository()