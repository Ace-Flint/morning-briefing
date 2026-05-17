#!/usr/bin/env python3
"""
Flint Daily Numbers Form Server
Simple web form for Ace/team to update business numbers each evening.
Runs on port 8080. Updates daily_numbers.json for the morning briefing.
"""

import json
import os
from datetime import date
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DAILY_NUMBERS_FILE = os.path.join(SCRIPT_DIR, "daily_numbers.json")

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Flint — Daily Numbers</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #0f0f0f;
    color: #f0f0f0;
    min-height: 100vh;
    padding: 20px;
  }}
  .header {{
    text-align: center;
    padding: 24px 0 32px;
  }}
  .header h1 {{
    font-size: 28px;
    font-weight: 700;
    letter-spacing: -0.5px;
  }}
  .header p {{
    color: #888;
    margin-top: 6px;
    font-size: 14px;
  }}
  .card {{
    background: #1a1a1a;
    border: 1px solid #2a2a2a;
    border-radius: 12px;
    padding: 24px;
    max-width: 480px;
    margin: 0 auto 16px;
  }}
  .card h2 {{
    font-size: 13px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #888;
    margin-bottom: 20px;
  }}
  .field {{
    margin-bottom: 18px;
  }}
  label {{
    display: block;
    font-size: 14px;
    color: #ccc;
    margin-bottom: 6px;
    font-weight: 500;
  }}
  input {{
    width: 100%;
    background: #111;
    border: 1px solid #333;
    border-radius: 8px;
    padding: 12px 14px;
    color: #f0f0f0;
    font-size: 16px;
    outline: none;
    transition: border-color 0.2s;
  }}
  input:focus {{
    border-color: #555;
  }}
  input::placeholder {{
    color: #444;
  }}
  .submit-btn {{
    width: 100%;
    max-width: 480px;
    margin: 8px auto 0;
    display: block;
    background: #f0f0f0;
    color: #0f0f0f;
    border: none;
    border-radius: 10px;
    padding: 16px;
    font-size: 16px;
    font-weight: 700;
    cursor: pointer;
    letter-spacing: 0.3px;
  }}
  .submit-btn:active {{
    opacity: 0.85;
  }}
  .success {{
    text-align: center;
    padding: 60px 20px;
    max-width: 480px;
    margin: 0 auto;
  }}
  .success h2 {{
    font-size: 24px;
    font-weight: 700;
    margin-bottom: 10px;
  }}
  .success p {{
    color: #888;
    font-size: 15px;
    line-height: 1.5;
  }}
  .date-label {{
    text-align: center;
    color: #555;
    font-size: 12px;
    margin-bottom: 24px;
  }}
</style>
</head>
<body>
<div class="header">
  <h1>Flint</h1>
  <p>End-of-day numbers for tomorrow's briefing</p>
</div>
<p class="date-label">Updating for {date}</p>

<form method="POST" action="/submit">
  <div class="card">
    <h2>Operations</h2>
    <div class="field">
      <label>Jobs scheduled tomorrow</label>
      <input type="number" name="jobs_scheduled_today" placeholder="0" min="0">
    </div>
    <div class="field">
      <label>Expected revenue tomorrow ($)</label>
      <input type="number" name="expected_revenue_today" placeholder="0" min="0" step="0.01">
    </div>
    <div class="field">
      <label>Route gaps / open spots</label>
      <input type="number" name="route_gaps" placeholder="0" min="0">
    </div>
    <div class="field">
      <label>WDI count this week</label>
      <input type="number" name="wdi_count_week" placeholder="0" min="0">
    </div>
  </div>

  <div class="card">
    <h2>Collections</h2>
    <div class="field">
      <label>AR collected today ($)</label>
      <input type="number" name="ar_collected_yesterday" placeholder="0" min="0" step="0.01">
    </div>
    <div class="field">
      <label>Unpaid / collections due ($)</label>
      <input type="number" name="collections_unpaid_yesterday" placeholder="0" min="0" step="0.01">
    </div>
    <div class="field">
      <label>Tech production target ($)</label>
      <input type="number" name="tech_production_target" placeholder="0" min="0" step="0.01">
    </div>
  </div>

  <button type="submit" class="submit-btn">Send to Flint</button>
</form>
</body>
</html>
"""

SUCCESS_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Flint — Done</title>
<style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #0f0f0f;
    color: #f0f0f0;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 20px;
  }}
  h2 {{ font-size: 26px; margin-bottom: 12px; }}
  p {{ color: #888; font-size: 15px; line-height: 1.6; }}
  .check {{ font-size: 48px; margin-bottom: 20px; }}
</style>
</head>
<body>
<div>
  <div class="check">&#10003;</div>
  <h2>Flint has the numbers.</h2>
  <p>Briefing sends to Ace at 6am tomorrow.<br>You're done for the day.</p>
</div>
</body>
</html>
"""


class FormHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        print(f"[{self.address_string()}] {format % args}")

    def do_GET(self):
        if self.path == "/" or self.path == "/form":
            today = date.today().strftime("%A, %B %d")
            html = FORM_HTML.format(date=today)
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(html.encode())
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/submit":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode()
            params = parse_qs(body)

            def val(key):
                v = params.get(key, [""])[0].strip()
                return v if v else "0"

            numbers = {
                "date": date.today().isoformat(),
                "jobs_scheduled_today": val("jobs_scheduled_today"),
                "expected_revenue_today": val("expected_revenue_today"),
                "collections_unpaid_yesterday": val("collections_unpaid_yesterday"),
                "wdi_count_week": val("wdi_count_week"),
                "route_gaps": val("route_gaps"),
                "tech_production_target": val("tech_production_target"),
                "ar_collected_yesterday": val("ar_collected_yesterday"),
            }

            with open(DAILY_NUMBERS_FILE, "w") as f:
                json.dump(numbers, f, indent=2)

            print(f"[Flint] Numbers updated: {numbers}")

            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(SUCCESS_HTML.encode())
        else:
            self.send_response(404)
            self.end_headers()


if __name__ == "__main__":
    port = 8080
    server = HTTPServer(("0.0.0.0", port), FormHandler)
    print(f"[Flint] Form server running on port {port}")
    print(f"[Flint] Open http://localhost:{port} to enter numbers")
    server.serve_forever()
