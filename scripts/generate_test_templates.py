#!/usr/bin/env python3
"""
SOAP Test Template Generator
Generates XML test templates and Flux-Taster test cases
"""

import json
from pathlib import Path
from typing import Dict, List
from datetime import datetime


class TestTemplateGenerator:
    def __init__(self, metadata_file: str):
        self.metadata_file = Path(metadata_file)
        self.protocols = self.load_metadata()
        self.output_dir = Path("/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/test_templates")

    def load_metadata(self) -> Dict:
        """Load protocol metadata from JSON"""
        with open(self.metadata_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def generate_soap_request_xml(self, protocol_id: str, protocol_data: Dict) -> str:
        """Generate SOAP request XML based on input fields"""
        if not protocol_data.get("input"):
            return ""

        input_spec = protocol_data["input"]
        service_name = protocol_data.get("service_name", protocol_id)

        # Build field values
        field_values = []
        for field in input_spec["fields"]:
            field_name = field["name"]
            default = field["default_value"] or "TEST_VALUE"
            description = field["description"]

            field_values.append(f'      <{field_name}>{default}</{field_name}> <!-- {description} -->')

        fields_xml = "\n".join(field_values)

        # SOAP envelope
        soap_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"
               xmlns:nstep="http://ipcc.com/nstepw">
  <soap:Header/>
  <soap:Body>
    <nstep:{protocol_id}Request>
      <!-- {service_name} -->
{fields_xml}
    </nstep:{protocol_id}Request>
  </soap:Body>
</soap:Envelope>'''

        return soap_xml

    def generate_expected_response_pattern(self, protocol_id: str, protocol_data: Dict) -> str:
        """Generate expected response pattern for validation"""
        if not protocol_data.get("output"):
            return ""

        output_spec = protocol_data["output"]

        # Build field expectations
        field_patterns = []
        for field in output_spec["fields"]:
            field_name = field["name"]
            description = field["description"]

            if "ResCode" in field_name or "응답코드" in description:
                field_patterns.append(f'      <{field_name}>0</{field_name}> <!-- Success response -->')
            else:
                field_patterns.append(f'      <{field_name}>*</{field_name}> <!-- {description} -->')

        fields_xml = "\n".join(field_patterns)

        response_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Expected Response Pattern for {protocol_id} -->
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <{protocol_id}Response>
{fields_xml}
    </{protocol_id}Response>
  </soap:Body>
</soap:Envelope>'''

        return response_xml

    def generate_flux_taster_testcase(self, protocol_id: str, protocol_data: Dict) -> Dict:
        """Generate Flux-Taster test case JSON"""
        service_name = protocol_data.get("service_name", protocol_id)

        # Generate request body
        request_xml = self.generate_soap_request_xml(protocol_id, protocol_data)

        # Build assertions
        assertions = [
            {
                "field": "status_code",
                "rule_type": "EXACT_MATCH",
                "expected_value": "200",
                "description": "HTTP status should be 200"
            },
            {
                "field": "body",
                "rule_type": "CONTAINS",
                "expected_value": "<ResCode>0</ResCode>",
                "description": "Response code should be 0 (success)"
            },
            {
                "field": "response_time",
                "rule_type": "LESS_THAN",
                "expected_value": "5000",
                "description": "Response time should be under 5 seconds"
            }
        ]

        # Extract required fields from input spec
        variables = {}
        if protocol_data.get("input"):
            for field in protocol_data["input"]["fields"]:
                variables[field["name"]] = {
                    "description": field["description"],
                    "default": field["default_value"],
                    "size": field["size"]
                }

        testcase = {
            "name": f"{protocol_id} - {service_name}",
            "description": f"SOAP 테스트: {service_name}",
            "protocol": "SOAP",
            "endpoint_url": "http://localhost:8080/soap/nstepw",  # Update with actual endpoint
            "method": "POST",
            "request_headers": {
                "Content-Type": "text/xml; charset=utf-8",
                "SOAPAction": protocol_id
            },
            "request_body": request_xml,
            "timeout": 30,
            "retry_count": 0,
            "assertions": assertions,
            "variables": variables,
            "tags": f"nstepw,soap,{protocol_id.lower()}"
        }

        return testcase

    def generate_all_templates(self):
        """Generate test templates for all protocols"""
        # Create output directories
        xml_dir = self.output_dir / "xml"
        json_dir = self.output_dir / "testcases"
        xml_dir.mkdir(parents=True, exist_ok=True)
        json_dir.mkdir(parents=True, exist_ok=True)

        test_suite = {
            "suite_name": "NSTEPW SOAP Protocol Test Suite",
            "description": "Complete SOAP protocol tests for NW001-NW048",
            "created_at": datetime.now().isoformat(),
            "total_protocols": len(self.protocols),
            "testcases": []
        }

        print(f"Generating test templates for {len(self.protocols)} protocols...\n")

        for protocol_id, protocol_data in sorted(self.protocols.items()):
            print(f"Generating {protocol_id}: {protocol_data.get('service_name', 'Unknown')}")

            # Generate request XML
            request_xml = self.generate_soap_request_xml(protocol_id, protocol_data)
            if request_xml:
                xml_file = xml_dir / f"{protocol_id}_request.xml"
                xml_file.write_text(request_xml, encoding='utf-8')

            # Generate expected response pattern
            response_pattern = self.generate_expected_response_pattern(protocol_id, protocol_data)
            if response_pattern:
                xml_file = xml_dir / f"{protocol_id}_response_pattern.xml"
                xml_file.write_text(response_pattern, encoding='utf-8')

            # Generate Flux-Taster test case
            testcase = self.generate_flux_taster_testcase(protocol_id, protocol_data)
            test_suite["testcases"].append(testcase)

            json_file = json_dir / f"{protocol_id}_testcase.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(testcase, f, ensure_ascii=False, indent=2)

        # Save complete test suite
        suite_file = self.output_dir / "complete_test_suite.json"
        with open(suite_file, 'w', encoding='utf-8') as f:
            json.dump(test_suite, f, ensure_ascii=False, indent=2)

        print(f"\n{'='*60}")
        print(f"Test Template Generation Complete")
        print(f"{'='*60}")
        print(f"XML Templates: {xml_dir}")
        print(f"Test Cases: {json_dir}")
        print(f"Complete Suite: {suite_file}")
        print(f"{'='*60}\n")

    def generate_summary_report(self):
        """Generate summary report"""
        report = []
        report.append("="*80)
        report.append("NSTEPW SOAP Protocol Test Suite Summary")
        report.append("="*80)
        report.append(f"Total Protocols: {len(self.protocols)}")
        report.append("")
        report.append(f"{'Protocol':<10} {'Service Name':<50}")
        report.append("-"*80)

        for protocol_id, protocol_data in sorted(self.protocols.items()):
            service_name = protocol_data.get("service_name", "Unknown")
            report.append(f"{protocol_id:<10} {service_name:<50}")

        report.append("="*80)

        report_file = self.output_dir / "test_suite_summary.txt"
        report_file.write_text("\n".join(report), encoding='utf-8')

        print("\n".join(report))
        print(f"\nSummary saved to: {report_file}")


def main():
    metadata_file = "/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/data/protocols_metadata.json"

    print("Starting Test Template Generator...\n")

    generator = TestTemplateGenerator(metadata_file)
    generator.generate_all_templates()
    generator.generate_summary_report()

    print("\n✅ Test template generation complete!")


if __name__ == "__main__":
    main()
