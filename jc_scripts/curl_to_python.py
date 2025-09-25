from flask import Flask, request, render_template_string, jsonify
import json
import shlex
from urllib.parse import urlparse, parse_qs

app = Flask(__name__)

# --- Converter Logic ---
def curl_to_requests(curl_command: str) -> str:
    curl_command = curl_command.strip()
    if curl_command.startswith("curl"):
        curl_command = curl_command[4:].strip()

    tokens = shlex.split(curl_command)

    method = "GET"
    url = None
    headers = {}
    cookies = {}
    data = None
    json_data = None

    i = 0
    while i < len(tokens):
        token = tokens[i]

        if token in ["-X", "--request"]:
            method = tokens[i + 1].upper()
            i += 2
            continue
        elif token.startswith("http"):
            url = token
        elif token in ["-H", "--header"]:
            header = tokens[i + 1]
            if ":" in header:
                key, value = header.split(":", 1)
                key, value = key.strip(), value.strip()
                if key.lower() == "cookie":
                    for c in value.split(";"):
                        if "=" in c:
                            ck, cv = c.strip().split("=", 1)
                            cookies[ck] = cv
                else:
                    headers[key] = value
            i += 2
            continue
        elif token in ["-d", "--data", "--data-raw", "--data-binary"]:
            data = tokens[i + 1]
            try:
                json_data = json.loads(data)
            except:
                pass
            i += 2
            continue
        i += 1

    params = {}
    if url and "?" in url:
        parsed = urlparse(url)
        params = {k: v[0] if len(v) == 1 else v for k, v in parse_qs(parsed.query).items()}
        url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

    code = ["import requests\n"]

    code.append("url = " + repr(url))

    if params:
        code.append("\nparams = " + json.dumps(params, indent=4))

    if headers:
        code.append("\nheaders = " + json.dumps(headers, indent=4))

    if cookies:
        code.append("\ncookies = " + json.dumps(cookies, indent=4))

    if json_data:
        code.append("\njson_data = " + json.dumps(json_data, indent=4))
    elif data:
        code.append("\ndata = " + repr(data))

    request_line = f"\nresponse = requests.{method.lower()}(url"
    if params:
        request_line += ", params=params"
    if headers:
        request_line += ", headers=headers"
    if cookies:
        request_line += ", cookies=cookies"
    if json_data:
        request_line += ", json=json_data"
    elif data:
        request_line += ", data=data"
    request_line += ")\n"

    code.append(request_line)
    code.append("print(response.text)\n")

    return "\n".join(code)


# --- HTML Template ---
HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>cURL → Python Converter</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #f9f9f9; }
        textarea, pre { width: 100%; font-family: monospace; font-size: 14px; }
        textarea { height: 180px; padding: 10px; }
        button { margin-top: 10px; padding: 10px 20px; background: #007BFF; color: white; border: none; cursor: pointer; border-radius: 5px; }
        button:hover { background: #0056b3; }
        pre { background: #222; color: #0f0; padding: 15px; border-radius: 5px; white-space: pre-wrap; }
        .container { max-width: 900px; margin: auto; background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); }
    </style>
</head>
<body>
    <div class="container">
        <h2>cURL → Python Converter</h2>
        <form id="convertForm">
            <label><strong>Paste your cURL command:</strong></label><br>
            <textarea id="curl_input" placeholder="Paste your cURL command here..."></textarea><br>
            <button type="submit">Convert</button>
        </form>

        <h3>Generated Python Code:</h3>
        <pre id="output"></pre>
        <button id="copyBtn" style="display:none;">Copy to Clipboard</button>
    </div>

    <script>
        document.getElementById("convertForm").addEventListener("submit", async function(e) {
            e.preventDefault();
            const curl_input = document.getElementById("curl_input").value;

            const res = await fetch("/convert", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ curl: curl_input })
            });

            const data = await res.json();
            const output = document.getElementById("output");
            const copyBtn = document.getElementById("copyBtn");

            if (data.python_code) {
                output.textContent = data.python_code;
                copyBtn.style.display = "inline-block";
            } else {
                output.textContent = data.error;
                copyBtn.style.display = "none";
            }
        });

        document.getElementById("copyBtn").addEventListener("click", function() {
            const text = document.getElementById("output").textContent;

            // Fallback for browsers where navigator.clipboard may not work
            if (navigator.clipboard && window.isSecureContext) {
                navigator.clipboard.writeText(text).then(() => {
                    alert("Python code copied to clipboard!");
                });
            } else {
                const textarea = document.createElement("textarea");
                textarea.value = text;
                document.body.appendChild(textarea);
                textarea.select();
                document.execCommand("copy");
                document.body.removeChild(textarea);
                alert("Python code copied (fallback method)!");
            }
        });
    </script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML_PAGE)

@app.route("/convert", methods=["POST"])
def convert():
    try:
        payload = request.get_json()
        curl_command = payload.get("curl", "").strip()
        if not curl_command:
            return jsonify({"error": "Empty cURL command"}), 400

        python_code = curl_to_requests(curl_command)
        return jsonify({"python_code": python_code})

    except Exception as e:
        return jsonify({"error": str(e)}), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003, debug=True)
