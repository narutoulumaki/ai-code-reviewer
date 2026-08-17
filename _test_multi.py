"""Test multiple languages and review depths."""
import requests
import re

# Test 1: JavaScript + Quick Scan
js_code = '''
function handleInput(userInput) {
    document.getElementById("output").innerHTML = userInput;
    var x = eval(userInput);
    if (x == "5") {
        console.log("match");
    }
}

function fetchData(url) {
    var xhr = new XMLHttpRequest();
    xhr.open("GET", url, false);
    xhr.send();
    return JSON.parse(xhr.responseText);
}
'''

print("=== Test 1: JavaScript + Quick Scan ===")
resp = requests.post(
    "http://127.0.0.1:8000/review",
    data={"code": js_code, "language": "JavaScript", "review_depth": "Quick Scan"},
)
print(f"Status: {resp.status_code}")
cards = resp.text.count('class="issue-card ')
print(f"Issue cards: {cards}")
if "Review Results" in resp.text:
    print("[OK] Results rendered")
if "JavaScript" in resp.text:
    print("[OK] JavaScript language badge shown")
if "Quick Scan" in resp.text:
    print("[OK] Quick Scan depth badge shown")

# Test 2: Java + Deep Audit
java_code = '''
public class UserService {
    public String getUser(String id) {
        String query = "SELECT * FROM users WHERE id = '" + id + "'";
        Connection conn = DriverManager.getConnection(url);
        Statement stmt = conn.createStatement();
        ResultSet rs = stmt.executeQuery(query);
        return rs.getString("name");
    }

    public void processFile(String path) throws Exception {
        FileInputStream fis = new FileInputStream(path);
        byte[] data = new byte[1024];
        fis.read(data);
    }
}
'''

print("\n=== Test 2: Java + Deep Audit ===")
resp2 = requests.post(
    "http://127.0.0.1:8000/review",
    data={"code": java_code, "language": "Java", "review_depth": "Deep Audit"},
)
print(f"Status: {resp2.status_code}")
cards2 = resp2.text.count('class="issue-card ')
print(f"Issue cards: {cards2}")
if "Review Results" in resp2.text:
    print("[OK] Results rendered")
if "Java" in resp2.text:
    print("[OK] Java language badge shown")
if "Deep Audit" in resp2.text:
    print("[OK] Deep Audit depth badge shown")

# Test 3: C++ + Standard Review
cpp_code = '''
#include <iostream>
#include <cstring>

void processInput(char* input) {
    char buffer[64];
    strcpy(buffer, input);
    printf(buffer);
}

int* createArray() {
    int* arr = new int[100];
    arr[0] = 42;
    return arr;
}

int main() {
    char* ptr = nullptr;
    *ptr = 5;
    return 0;
}
'''

print("\n=== Test 3: C++ + Standard Review ===")
resp3 = requests.post(
    "http://127.0.0.1:8000/review",
    data={"code": cpp_code, "language": "C++", "review_depth": "Standard Review"},
)
print(f"Status: {resp3.status_code}")
cards3 = resp3.text.count('class="issue-card ')
print(f"Issue cards: {cards3}")
if "Review Results" in resp3.text:
    print("[OK] Results rendered")
if "C++" in resp3.text:
    print("[OK] C++ language badge shown")

print("\n=== Summary ===")
print(f"JavaScript Quick Scan: {cards} issues")
print(f"Java Deep Audit: {cards2} issues")
print(f"C++ Standard Review: {cards3} issues")
print("All tests passed!" if all([cards > 0, cards2 > 0, cards3 > 0]) else "SOME TESTS FAILED")
