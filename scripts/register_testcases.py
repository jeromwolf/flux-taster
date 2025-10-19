#!/usr/bin/env python3
"""
Flux-Taster Test Case Registration
Registers all NSTEPW SOAP test cases to Flux-Taster API
"""

import json
import requests
from pathlib import Path
from typing import Dict, List, Optional
import time


class FluxTasterClient:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
        self.suite_id = None

    def create_test_suite(self, name: str, description: str, service_type: str = "SOAP") -> Optional[int]:
        """Create a test suite"""
        url = f"{self.base_url}/api/taster/suites"

        payload = {
            "name": name,
            "description": description,
            "service_type": service_type,
            "is_active": True,
            "tags": "nstepw,soap,automated"
        }

        try:
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            suite_id = data.get("id")
            print(f"✓ Created test suite: {name} (ID: {suite_id})")
            return suite_id
        except requests.exceptions.RequestException as e:
            print(f"✗ Failed to create test suite: {e}")
            if hasattr(e.response, 'text'):
                print(f"  Response: {e.response.text}")
            return None

    def create_test_case(self, suite_id: int, testcase: Dict) -> Optional[int]:
        """Create a test case"""
        url = f"{self.base_url}/api/taster/cases"

        # Map testcase format to API format
        payload = {
            "suite_id": suite_id,
            "name": testcase["name"],
            "description": testcase["description"],
            "protocol": testcase["protocol"],
            "endpoint_url": testcase["endpoint_url"],
            "method": testcase["method"],
            "request_headers": testcase.get("request_headers", {}),
            "request_body": testcase.get("request_body", ""),
            "timeout": testcase.get("timeout", 30),
            "retry_count": testcase.get("retry_count", 0),
            "is_active": True,
            "assertions": testcase.get("assertions", []),
            "tags": testcase.get("tags", "")
        }

        try:
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            case_id = data.get("id")
            return case_id
        except requests.exceptions.RequestException as e:
            print(f"✗ Failed to create test case '{testcase['name']}': {e}")
            if hasattr(e.response, 'text'):
                print(f"  Response: {e.response.text}")
            return None

    def get_suites(self) -> List[Dict]:
        """Get all test suites"""
        url = f"{self.base_url}/api/taster/suites"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"✗ Failed to get test suites: {e}")
            return []

    def check_health(self) -> bool:
        """Check if Flux-Taster API is available"""
        try:
            response = self.session.get(f"{self.base_url}/api/docs")
            return response.status_code == 200
        except:
            return False


class TestCaseRegistrar:
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.client = FluxTasterClient(api_url)
        self.templates_dir = Path("/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/test_templates")
        self.suite_file = self.templates_dir / "complete_test_suite.json"

    def load_test_suite(self) -> Dict:
        """Load complete test suite from JSON"""
        with open(self.suite_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def register_all_testcases(self):
        """Register all test cases to Flux-Taster"""
        # Check API health
        print("Checking Flux-Taster API availability...")
        if not self.client.check_health():
            print("✗ Flux-Taster API is not available at http://localhost:8000")
            print("  Please ensure the server is running.")
            return False

        print("✓ Flux-Taster API is available\n")

        # Load test suite
        print("Loading test suite...")
        suite_data = self.load_test_suite()
        testcases = suite_data.get("testcases", [])
        print(f"✓ Loaded {len(testcases)} test cases\n")

        # Create test suite
        print("Creating test suite...")
        suite_id = self.client.create_test_suite(
            name=suite_data["suite_name"],
            description=suite_data["description"],
            service_type="SOAP"
        )

        if not suite_id:
            print("✗ Failed to create test suite")
            return False

        print()

        # Register test cases
        print(f"Registering {len(testcases)} test cases...")
        print("="*60)

        success_count = 0
        failed_count = 0
        case_ids = []

        for idx, testcase in enumerate(testcases, 1):
            protocol_id = testcase["name"].split(" - ")[0]
            print(f"[{idx}/{len(testcases)}] {protocol_id}: {testcase['description'][:40]}...")

            case_id = self.client.create_test_case(suite_id, testcase)

            if case_id:
                success_count += 1
                case_ids.append(case_id)
                print(f"    ✓ Created (ID: {case_id})")
            else:
                failed_count += 1
                print(f"    ✗ Failed")

            # Small delay to avoid overwhelming the API
            time.sleep(0.1)

        print("="*60)
        print(f"\nRegistration Summary:")
        print(f"  Total: {len(testcases)}")
        print(f"  Success: {success_count}")
        print(f"  Failed: {failed_count}")
        print(f"\n✅ Test suite ID: {suite_id}")

        # Save registration results
        results = {
            "suite_id": suite_id,
            "total_cases": len(testcases),
            "success_count": success_count,
            "failed_count": failed_count,
            "case_ids": case_ids
        }

        results_file = self.templates_dir / "registration_results.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        print(f"Registration results saved to: {results_file}")

        return success_count == len(testcases)


def main():
    print("="*60)
    print("Flux-Taster Test Case Registration")
    print("="*60)
    print()

    registrar = TestCaseRegistrar(api_url="http://localhost:8000")
    success = registrar.register_all_testcases()

    print()
    if success:
        print("✅ All test cases registered successfully!")
    else:
        print("⚠️  Some test cases failed to register. Check the output above.")

    print("\nNext steps:")
    print("  1. View test cases in Swagger UI: http://localhost:8000/api/docs")
    print("  2. Run test execution script when Flux-Fly is ready")


if __name__ == "__main__":
    main()
