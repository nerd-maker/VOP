"""
VirtualPharma-India smoke test.
Usage: python backend/tests/smoke_test.py
Run against the live docker-compose stack.
"""
import sys
import time
from uuid import uuid4

import httpx

BASE = "http://localhost:8000/api/v1"
TIMEOUT = 30.0
PASS = []
FAIL = []


def check(name, condition, detail=""):
    if condition:
        print(f"  PASS  {name}")
        PASS.append(name)
    else:
        print(f"  FAIL  {name}  {detail}")
        FAIL.append(name)


print("\n=== VirtualPharma-India Smoke Test ===\n")

# 1. Health check
r = httpx.get("http://localhost:8000/health", timeout=TIMEOUT)
check("Health endpoint", r.status_code == 200 and r.json().get("status") == "ok")

# 2. Auth - register + login
smoke_email = f"smoke-{uuid4().hex[:8]}@test.com"
register_response = httpx.post(
    f"{BASE}/auth/register",
    json={"email": smoke_email, "password": "SmokeTest123!"},
    timeout=TIMEOUT,
)
check(
    "Auth register succeeds",
    register_response.status_code == 201,
    register_response.text,
)
r = httpx.post(
    f"{BASE}/auth/login",
    data={"username": smoke_email, "password": "SmokeTest123!"},
    timeout=TIMEOUT,
)
check("Auth login returns token", r.status_code == 200 and "access_token" in r.json())
token = r.json().get("access_token", "")
headers = {"Authorization": f"Bearer {token}"}

# 3. Population profiles loaded
r = httpx.get(f"{BASE}/population/profiles", timeout=TIMEOUT)
profiles = r.json()
check("Population profiles loaded", len(profiles) >= 8)
maharashtra_profile = next(
    (profile for profile in profiles if "maharashtrian_adult_male" in profile.get("profile_name", "")),
    None,
)
check("Maharashtra profile exists", maharashtra_profile is not None)
if maharashtra_profile:
    detail_response = httpx.get(
        f"{BASE}/population/profiles/{maharashtra_profile['id']}",
        timeout=TIMEOUT,
    )
    profile_detail = detail_response.json()
    check(
        "Maharashtra CYP2C19*2 = 0.29",
        abs(profile_detail.get("cyp2c19_star2_freq", 0) - 0.29) < 0.02,
    )
    check(
        "Maharashtra weight <= 62kg",
        profile_detail.get("mean_body_weight_kg", 999) <= 62,
    )

# 4. Create a drug
r = httpx.post(
    f"{BASE}/drugs/",
    headers=headers,
    json={
        "name": "Isoniazid",
        "smiles": "OC(=O)c1ccncc1",
        "molecular_weight": 137.14,
        "logP": -0.64,
        "protein_binding": 10,
        "nat2_substrate": True,
        "drug_class": "TB Drug",
        "admin_routes": ["oral"],
    },
    timeout=TIMEOUT,
)
check("Create Isoniazid drug", r.status_code == 201, r.text)
drug_id = r.json().get("id") if r.status_code == 201 else None

# 5. Invalid SMILES rejected
r = httpx.post(
    f"{BASE}/drugs/",
    headers=headers,
    json={
        "name": "BadDrug",
        "smiles": "NOT_VALID_SMILES",
        "molecular_weight": 100,
        "logP": 1.0,
        "protein_binding": 50,
    },
    timeout=TIMEOUT,
)
check("Invalid SMILES returns 422", r.status_code == 422, r.text)

# 6. Dispatch simulation
if maharashtra_profile and drug_id:
    r = httpx.post(
        f"{BASE}/simulations/",
        headers=headers,
        json={
            "drug_id": drug_id,
            "population_id": maharashtra_profile["id"],
            "species": "human_indian",
            "dose_mg": 300,
            "admin_route": "oral",
            "duration_hr": 24,
        },
        timeout=TIMEOUT,
    )
    check("Simulation dispatched", r.status_code == 201, r.text)
    job_id = r.json().get("id") if r.status_code == 201 else None

    print("  Waiting for simulation to complete...")
    completed = False
    for _ in range(30):
        r = httpx.get(f"{BASE}/simulations/{job_id}", headers=headers, timeout=TIMEOUT)
        status = r.json().get("status")
        if status == "complete":
            completed = True
            break
        if status == "failed":
            print(f"  Simulation failed: {r.json().get('error_message', 'unknown')}")
            break
        time.sleep(1)
    check("Simulation completed within 30s", completed)

    if completed:
        r = httpx.get(f"{BASE}/simulations/{job_id}/result", headers=headers, timeout=TIMEOUT)
        check("Result endpoint returns 200", r.status_code == 200, r.text)
        result = r.json() if r.status_code == 200 else {}
        check("Result has time_hr array", "time_hr" in result and len(result["time_hr"]) > 0)
        check("Result has Cmax > 0", result.get("Cmax", 0) > 0)
        check("Result has AUC > 0", result.get("AUC", 0) > 0)
else:
    print("  SKIP  Simulation tests - missing drug or population data")

print(f"\n=== RESULTS: {len(PASS)} passed, {len(FAIL)} failed ===")
if FAIL:
    print("FAILED:", ", ".join(FAIL))
    sys.exit(1)

print("ALL CHECKS PASSED")
