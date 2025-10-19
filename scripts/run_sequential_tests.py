#!/usr/bin/env python3
"""
Sequential SOAP Test Execution
Executes all NSTEPW SOAP tests in order and generates report
"""

import json
import requests
from pathlib import Path
from typing import Dict, List, Optional
import time
from datetime import datetime
from collections import defaultdict


class TestExecutor:
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.base_url = api_url
        self.session = requests.Session()
        self.results = []

    def execute_test_case(self, case_id: int) -> Optional[Dict]:
        """Execute a single test case"""
        url = f"{self.base_url}/api/taster/execute/{case_id}"

        try:
            response = self.session.post(url, json={})
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"  ✗ Execution failed: {e}")
            return None

    def get_test_result(self, result_id: int) -> Optional[Dict]:
        """Get test result details"""
        url = f"{self.base_url}/api/taster/results/{result_id}"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"  ✗ Failed to get result: {e}")
            return None

    def get_test_cases(self, suite_id: int) -> List[Dict]:
        """Get all test cases for a suite"""
        url = f"{self.base_url}/api/taster/suites/{suite_id}/cases"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"✗ Failed to get test cases: {e}")
            return []


class SequentialTestRunner:
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.executor = TestExecutor(api_url)
        self.templates_dir = Path("/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/test_templates")
        self.output_dir = Path("/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/test_results")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def load_registration_results(self) -> Dict:
        """Load registration results to get suite and case IDs"""
        results_file = self.templates_dir / "registration_results.json"

        if not results_file.exists():
            print("✗ Registration results not found. Please run register_testcases.py first.")
            return {}

        with open(results_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def run_all_tests(self, suite_id: int, delay_between_tests: float = 1.0):
        """Run all tests in the suite sequentially"""
        print(f"Getting test cases for suite {suite_id}...")
        test_cases = self.executor.get_test_cases(suite_id)

        if not test_cases:
            print("✗ No test cases found")
            return []

        total = len(test_cases)
        print(f"✓ Found {total} test cases\n")

        print("="*80)
        print("Starting Sequential Test Execution")
        print("="*80)

        results = []
        success_count = 0
        failure_count = 0
        error_count = 0

        start_time = datetime.now()

        for idx, test_case in enumerate(test_cases, 1):
            case_id = test_case["id"]
            case_name = test_case["name"]

            print(f"\n[{idx}/{total}] Executing: {case_name}")
            print(f"  Case ID: {case_id}")
            print(f"  Endpoint: {test_case.get('endpoint_url', 'N/A')}")

            exec_start = time.time()

            # Execute test
            exec_result = self.executor.execute_test_case(case_id)

            exec_duration = time.time() - exec_start

            if exec_result:
                result_id = exec_result.get("id")
                status = exec_result.get("status", "UNKNOWN")
                passed = exec_result.get("passed", False)

                # Get detailed result
                detailed_result = self.executor.get_test_result(result_id) if result_id else None

                result_data = {
                    "index": idx,
                    "case_id": case_id,
                    "case_name": case_name,
                    "result_id": result_id,
                    "status": status,
                    "passed": passed,
                    "execution_time": exec_duration,
                    "timestamp": datetime.now().isoformat(),
                    "details": detailed_result
                }

                results.append(result_data)

                if passed:
                    success_count += 1
                    print(f"  ✓ PASSED (Status: {status}, Time: {exec_duration:.2f}s)")
                else:
                    failure_count += 1
                    print(f"  ✗ FAILED (Status: {status})")
                    if detailed_result:
                        error_msg = detailed_result.get("error_message", "Unknown error")
                        print(f"    Error: {error_msg}")
            else:
                error_count += 1
                result_data = {
                    "index": idx,
                    "case_id": case_id,
                    "case_name": case_name,
                    "status": "ERROR",
                    "passed": False,
                    "execution_time": exec_duration,
                    "timestamp": datetime.now().isoformat(),
                    "error": "Failed to execute test"
                }
                results.append(result_data)
                print(f"  ✗ ERROR")

            # Delay between tests
            if idx < total:
                time.sleep(delay_between_tests)

        end_time = datetime.now()
        total_duration = (end_time - start_time).total_seconds()

        print("\n" + "="*80)
        print("Test Execution Summary")
        print("="*80)
        print(f"Total Tests: {total}")
        print(f"Passed: {success_count} ({success_count/total*100:.1f}%)")
        print(f"Failed: {failure_count} ({failure_count/total*100:.1f}%)")
        print(f"Errors: {error_count} ({error_count/total*100:.1f}%)")
        print(f"Total Duration: {total_duration:.2f}s")
        print(f"Average Time: {total_duration/total:.2f}s per test")
        print("="*80)

        return results

    def generate_report(self, results: List[Dict], suite_id: int):
        """Generate detailed test report"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save JSON report
        json_report = {
            "suite_id": suite_id,
            "execution_timestamp": datetime.now().isoformat(),
            "total_tests": len(results),
            "passed": sum(1 for r in results if r.get("passed")),
            "failed": sum(1 for r in results if not r.get("passed") and r.get("status") != "ERROR"),
            "errors": sum(1 for r in results if r.get("status") == "ERROR"),
            "results": results
        }

        json_file = self.output_dir / f"test_report_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_report, f, ensure_ascii=False, indent=2)

        print(f"\n✓ JSON report saved to: {json_file}")

        # Generate HTML report
        html_report = self.generate_html_report(json_report)
        html_file = self.output_dir / f"test_report_{timestamp}.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_report)

        print(f"✓ HTML report saved to: {html_file}")

        # Generate text summary
        text_report = self.generate_text_report(json_report)
        text_file = self.output_dir / f"test_summary_{timestamp}.txt"
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write(text_report)

        print(f"✓ Text summary saved to: {text_file}")

    def generate_text_report(self, report: Dict) -> str:
        """Generate text-based summary report"""
        lines = []
        lines.append("="*80)
        lines.append("NSTEPW SOAP Protocol Test Execution Report")
        lines.append("="*80)
        lines.append(f"Suite ID: {report['suite_id']}")
        lines.append(f"Execution Time: {report['execution_timestamp']}")
        lines.append(f"Total Tests: {report['total_tests']}")
        lines.append(f"Passed: {report['passed']}")
        lines.append(f"Failed: {report['failed']}")
        lines.append(f"Errors: {report['errors']}")
        lines.append("="*80)
        lines.append("")
        lines.append("Detailed Results:")
        lines.append("-"*80)

        for result in report['results']:
            status_icon = "✓" if result.get("passed") else "✗"
            lines.append(f"{status_icon} [{result['index']:2d}] {result['case_name']}")
            lines.append(f"    Status: {result['status']}, Time: {result.get('execution_time', 0):.2f}s")

            if not result.get("passed"):
                error = result.get("error") or (result.get("details", {}).get("error_message", "Unknown error"))
                lines.append(f"    Error: {error}")

            lines.append("")

        lines.append("="*80)

        return "\n".join(lines)

    def generate_html_report(self, report: Dict) -> str:
        """Generate HTML report"""
        passed_pct = (report['passed'] / report['total_tests'] * 100) if report['total_tests'] > 0 else 0

        rows = []
        for result in report['results']:
            status_class = "success" if result.get("passed") else "danger"
            status_text = "PASSED" if result.get("passed") else "FAILED"

            rows.append(f'''
            <tr class="table-{status_class}">
                <td>{result['index']}</td>
                <td>{result['case_name']}</td>
                <td><span class="badge bg-{status_class}">{status_text}</span></td>
                <td>{result.get('execution_time', 0):.2f}s</td>
            </tr>
            ''')

        rows_html = "\n".join(rows)

        html = f'''
        <!DOCTYPE html>
        <html lang="ko">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>NSTEPW SOAP Test Report</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        </head>
        <body>
            <div class="container my-5">
                <h1 class="mb-4">NSTEPW SOAP Protocol Test Report</h1>

                <div class="card mb-4">
                    <div class="card-body">
                        <h5 class="card-title">Execution Summary</h5>
                        <table class="table">
                            <tr><th>Suite ID</th><td>{report['suite_id']}</td></tr>
                            <tr><th>Execution Time</th><td>{report['execution_timestamp']}</td></tr>
                            <tr><th>Total Tests</th><td>{report['total_tests']}</td></tr>
                            <tr><th>Passed</th><td class="text-success">{report['passed']} ({passed_pct:.1f}%)</td></tr>
                            <tr><th>Failed</th><td class="text-danger">{report['failed']}</td></tr>
                            <tr><th>Errors</th><td class="text-warning">{report['errors']}</td></tr>
                        </table>
                    </div>
                </div>

                <div class="card">
                    <div class="card-body">
                        <h5 class="card-title">Test Results</h5>
                        <table class="table table-striped">
                            <thead>
                                <tr>
                                    <th>#</th>
                                    <th>Test Case</th>
                                    <th>Status</th>
                                    <th>Time</th>
                                </tr>
                            </thead>
                            <tbody>
                                {rows_html}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </body>
        </html>
        '''

        return html


def main():
    print("="*80)
    print("Sequential SOAP Test Execution")
    print("="*80)
    print()

    runner = SequentialTestRunner(api_url="http://localhost:8000")

    # Load registration results to get suite ID
    reg_results = runner.load_registration_results()

    if not reg_results:
        return

    suite_id = reg_results.get("suite_id")

    if not suite_id:
        print("✗ Suite ID not found in registration results")
        return

    print(f"Suite ID: {suite_id}")
    print(f"Registered Cases: {reg_results.get('success_count', 0)}\n")

    # Run tests
    results = runner.run_all_tests(suite_id, delay_between_tests=0.5)

    if results:
        # Generate reports
        print("\nGenerating reports...")
        runner.generate_report(results, suite_id)

        print("\n✅ Test execution complete!")
    else:
        print("\n✗ No tests were executed")


if __name__ == "__main__":
    main()
