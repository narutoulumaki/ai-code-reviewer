"""Quick test script for the review endpoint."""
import requests
import re

code = '''import pickle
import os

def process_data(items=[]):
    items.append("new")
    return items

def get_user(id):
    query = "SELECT * FROM users WHERE id = " + str(id)
    return execute_query(query)

password = "admin123"

def read_file(path):
    f = open(path)
    data = f.read()
    return data

eval(input("Enter expression: "))
'''

resp = requests.post(
    "http://127.0.0.1:8000/review",
    data={
        "code": code,
        "language": "Python",
        "review_depth": "Standard Review",
    },
)

print(f"Status: {resp.status_code}")
print(f"Length: {len(resp.text)}")

if "Review Results" in resp.text:
    print("[OK] Results page rendered")
else:
    print("[FAIL] Results page NOT found")

if "issue-card" in resp.text:
    count = resp.text.count('class="issue-card ')
    print(f"[OK] Found {count} issue cards")
else:
    print("[FAIL] No issue cards found")

if "Summary" in resp.text:
    print("[OK] Summary section present")

if "Review Error" in resp.text:
    print("[WARN] ERROR state detected")
    m = re.search(r'no-issues__text">(.*?)</p>', resp.text)
    if m:
        print(f"  Error: {m.group(1)}")

# Save full response for inspection
with open("_test_response.html", "w", encoding="utf-8") as f:
    f.write(resp.text)
print("Response saved to _test_response.html")
