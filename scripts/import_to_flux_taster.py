#!/usr/bin/env python3
"""
Flux-Taster Test Case Importer

Imports generated test cases into Flux-Taster via REST API.
"""

import json
import requests
import time
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class ImportResult:
    """Result of test case import"""
    system: str
    suite_id: Optional[int]
    suite_name: str
    imported_cases: int
    failed_cases: int
    errors: List[str]


class FluxTasterImporter:
    """Imports test cases into Flux-Taster"""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.suites_api = f"{base_url}/api/taster/suites"
        self.cases_api = f"{base_url}/api/taster/cases"
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json"
        })

    def create_test_suite(self, system: str, protocol_count: int) -> Optional[int]:
        """Create a test suite for a system"""

        suite_data = {
            "name": f"{system.upper()} SOAP Tests",
            "description": f"Automated SOAP protocol tests for {system.upper()} system ({protocol_count} protocols)",
            "service_type": "SOAP",
            "is_active": True,
            "tags": f"{system},soap,automated"
        }

        try:
            response = self.session.post(self.suites_api, json=suite_data)
            response.raise_for_status()

            suite = response.json()
            suite_id = suite.get('id')

            print(f"  ✅ Created suite: {suite_data['name']} (ID: {suite_id})")
            return suite_id

        except requests.exceptions.RequestException as e:
            print(f"  ❌ Failed to create suite for {system}: {e}")
            if hasattr(e.response, 'text'):
                print(f"     Response: {e.response.text}")
            return None

    def create_test_case(self, suite_id: int, case_data: Dict) -> Optional[int]:
        """Create a single test case"""

        # Transform data to new protocol-specific schema
        transformed_data = {
            "suite_id": suite_id,
            "name": case_data.get("name"),
            "description": case_data.get("description"),
            "protocol": case_data.get("protocol", "SOAP"),
            "protocol_config": {
                "endpoint_url": case_data.get("endpoint_url"),
                "method": case_data.get("method", "POST"),
                "headers": case_data.get("request_headers", {}),
                "body": case_data.get("request_body", ""),
                "soap_action": case_data.get("request_headers", {}).get("SOAPAction"),
                "metadata": case_data.get("metadata", {})
            },
            "priority": case_data.get("priority", 5),
            "timeout": case_data.get("timeout", 30),
            "retry_count": case_data.get("retry_count", 0),
            "assertions": case_data.get("assertions", []),
            "tags": case_data.get("tags"),
            "is_active": case_data.get("is_active", True)
        }

        try:
            response = self.session.post(self.cases_api, json=transformed_data)
            response.raise_for_status()

            case = response.json()
            case_id = case.get('id')

            return case_id

        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_detail = e.response.json()
                    error_msg = f"{e}: {error_detail}"
                except:
                    error_msg = f"{e}: {e.response.text[:200]}"

            return None

    def import_system_tests(self, system: str, test_cases: List[Dict]) -> ImportResult:
        """Import all test cases for a system"""

        print(f"\n{'='*60}")
        print(f"Importing {system.upper()} tests ({len(test_cases)} cases)...")
        print(f"{'='*60}")

        # Create test suite
        suite_id = self.create_test_suite(system, len(test_cases))

        if not suite_id:
            return ImportResult(
                system=system,
                suite_id=None,
                suite_name=f"{system.upper()} SOAP Tests",
                imported_cases=0,
                failed_cases=len(test_cases),
                errors=["Failed to create test suite"]
            )

        # Import test cases
        imported = 0
        failed = 0
        errors = []

        for idx, case_data in enumerate(test_cases, 1):
            case_name = case_data.get('name', 'Unknown')
            protocol = case_data.get('metadata', {}).get('protocol', 'Unknown')

            case_id = self.create_test_case(suite_id, case_data)

            if case_id:
                imported += 1
                print(f"  [{idx:3}/{len(test_cases)}] ✅ {protocol}: {case_name[:50]}")
            else:
                failed += 1
                error = f"Failed to import {protocol}: {case_name}"
                errors.append(error)
                print(f"  [{idx:3}/{len(test_cases)}] ❌ {error}")

            # Rate limiting - avoid overwhelming the API
            time.sleep(0.1)

        result = ImportResult(
            system=system,
            suite_id=suite_id,
            suite_name=f"{system.upper()} SOAP Tests",
            imported_cases=imported,
            failed_cases=failed,
            errors=errors
        )

        print(f"\n  📊 Summary: {imported} imported, {failed} failed")

        return result

    def import_all_tests(self, test_cases_dir: Path,
                        systems_priority: List[str] = None) -> List[ImportResult]:
        """Import all test cases from directory"""

        results = []

        # Default priority order
        if systems_priority is None:
            systems_priority = ["nstepw", "genesis", "icis", "nstepc",
                              "ktcard", "kpop", "mars", "mns"]

        print(f"\n{'#'*60}")
        print(f"# Starting Flux-Taster Test Import")
        print(f"# Base URL: {self.base_url}")
        print(f"{'#'*60}")

        # Import by priority
        for system in systems_priority:
            test_file = test_cases_dir / f"test_cases_{system}.json"

            if not test_file.exists():
                print(f"\n⚠️  Skipping {system}: test file not found")
                continue

            # Load test cases
            with open(test_file, 'r', encoding='utf-8') as f:
                test_cases = json.load(f)

            if not test_cases:
                print(f"\n⚠️  Skipping {system}: no test cases")
                continue

            # Import
            result = self.import_system_tests(system, test_cases)
            results.append(result)

            # Brief pause between systems
            time.sleep(0.5)

        return results

    def print_final_report(self, results: List[ImportResult]):
        """Print final import report"""

        print(f"\n{'#'*60}")
        print(f"# FINAL IMPORT REPORT")
        print(f"{'#'*60}\n")

        total_imported = sum(r.imported_cases for r in results)
        total_failed = sum(r.failed_cases for r in results)
        total_cases = total_imported + total_failed

        print(f"{'System':<15} {'Suite ID':<10} {'Imported':<10} {'Failed':<10}")
        print(f"{'-'*60}")

        for result in results:
            print(f"{result.system:<15} {str(result.suite_id):<10} "
                  f"{result.imported_cases:<10} {result.failed_cases:<10}")

        print(f"{'-'*60}")
        print(f"{'TOTAL':<15} {'':<10} {total_imported:<10} {total_failed:<10}")

        if total_failed > 0:
            print(f"\n⚠️  {total_failed} test cases failed to import")
            print("\nErrors:")
            for result in results:
                if result.errors:
                    print(f"\n  {result.system}:")
                    for error in result.errors[:5]:  # Show first 5 errors
                        print(f"    - {error}")
                    if len(result.errors) > 5:
                        print(f"    ... and {len(result.errors) - 5} more")

        success_rate = (total_imported / total_cases * 100) if total_cases > 0 else 0
        print(f"\n✅ Import Success Rate: {success_rate:.1f}% ({total_imported}/{total_cases})")

        print(f"\n{'#'*60}")
        print(f"# Next Steps:")
        print(f"#")
        print(f"# 1. Update endpoint URLs in test cases")
        print(f"# 2. Review and edit test cases in Swagger UI:")
        print(f"#    {self.base_url}/api/docs")
        print(f"# 3. Execute tests via API:")
        print(f"#    POST {self.base_url}/api/taster/execute/suite/{{suite_id}}")
        print(f"{'#'*60}\n")


def main():
    """Main execution"""

    # Configuration
    test_cases_dir = Path("/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/test_data/test_cases")
    base_url = "http://127.0.0.1:8000"

    # System priority order (largest first)
    systems_priority = [
        "nstepw",     # 47 cases
        "genesis",    # 20 cases
        "icis",       # 31 cases
        "nstepc",     # 16 cases
        "ktcard",     # 8 cases
        "kpop",       # 4 cases
        "mns",        # 2 cases
        "ikc",        # 1 case
        "mars",       # 1 case
    ]

    # Create importer
    importer = FluxTasterImporter(base_url)

    # Test API connectivity
    try:
        response = requests.get(f"{base_url}/api/docs")
        if response.status_code != 200:
            print(f"❌ Error: Cannot connect to Flux-Taster API at {base_url}")
            print(f"   Please ensure the server is running.")
            return
    except requests.exceptions.RequestException as e:
        print(f"❌ Error: Cannot connect to Flux-Taster API at {base_url}")
        print(f"   {e}")
        print(f"\n   Please ensure the server is running with:")
        print(f"   cd backend && source venv/bin/activate && python -m uvicorn app.main:app --reload")
        return

    # Import all tests
    results = importer.import_all_tests(test_cases_dir, systems_priority)

    # Print final report
    importer.print_final_report(results)


if __name__ == "__main__":
    main()
