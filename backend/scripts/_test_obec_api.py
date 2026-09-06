"""Test OBEC API endpoints with proper Thai encoding."""
import sys
import urllib.request
import urllib.parse
import json

sys.stdout.reconfigure(encoding='utf-8')

BASE = "http://localhost:8000/api/v1/curriculum"

def get(path, params):
    qs = urllib.parse.urlencode(params)
    url = f"{BASE}/{path}?{qs}"
    print(f"\n=== GET {path} ===")
    print(f"    params: {params}")
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            if 'items' in data:
                print(f"    total: {data['total']}")
                for item in data['items'][:3]:
                    print(f"      std={item.get('standard_code')} strand={item.get('strand_name')} "
                          f"grade={item.get('grade_level')} desc={item.get('indicator_description','')[:50]}")
                if data['total'] > 3:
                    print(f"      ... ({data['total'] - 3} more)")
            elif 'strands' in data:
                print(f"    strands ({data['total']}):")
                for s in data['strands']:
                    print(f"      - {s}")
            else:
                print(f"    keys: {list(data.keys())}")
                print(f"    data: {json.dumps(data, ensure_ascii=False)[:200]}")
    except Exception as e:
        print(f"    ERROR: {e}")

# Test 1: Science strands (วิทยาศาสตร์และเทคโนโลยี)
get("obec/strands", {"subject": "วิทยาศาสตร์และเทคโนโลยี", "year": 2560})

# Test 2: Additional science strands (วิทยาศาสตร์เพิ่มเติม)
get("obec/strands", {"subject": "วิทยาศาสตร์เพิ่มเติม", "year": 2560})

# Test 3: Geography strands (ภูมิศาสตร์)
get("obec/strands", {"subject": "ภูมิศาสตร์", "year": 2560})

# Test 4: Math strands (คณิตศาสตร์)
get("obec/strands", {"subject": "คณิตศาสตร์", "year": 2560})

# Test 5: Science indicators grade ป.1
get("obec/indicators", {"subject": "วิทยาศาสตร์และเทคโนโลยี", "grade": "ป.1", "year": 2560})

# Test 6: Additional science indicators
get("obec/indicators", {"subject": "วิทยาศาสตร์เพิ่มเติม", "year": 2560})

# Test 7: Geography indicators
get("obec/indicators", {"subject": "ภูมิศาสตร์", "year": 2560})

# Test 8: Math indicators grade ป.4
get("obec/indicators", {"subject": "คณิตศาสตร์", "grade": "ป.4", "year": 2560})

# Test 9: English enum "science" (should map to วิทยาศาสตร์และเทคโนโลยี)
get("obec/strands", {"subject": "science", "year": 2560})

# Test 10: English enum "geography" (should map to ภูมิศาสตร์)
get("obec/strands", {"subject": "geography", "year": 2560})

# Test 11: Social studies (สังคมศึกษา ศาสนา และวัฒนธรรม) 2551
get("obec/strands", {"subject": "สังคมศึกษา ศาสนา และวัฒนธรรม", "year": 2551})

# Test 12: Career (การงานอาชีพ) 2551
get("obec/strands", {"subject": "การงานอาชีพ", "year": 2551})

print("\n=== ALL TESTS DONE ===")
