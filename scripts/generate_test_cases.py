#!/usr/bin/env python3
"""
Test Case Generator for Flux-Taster

Generates test case definitions from protocol metadata
for import into Flux-Taster API.
"""

import json
from pathlib import Path
from typing import Dict, List
from dataclasses import dataclass, asdict


@dataclass
class TestAssertion:
    """Test assertion for validation"""
    field: str
    rule_type: str
    expected_value: str
    description: str = ""


@dataclass
class TestCase:
    """Complete test case for Flux-Taster"""
    suite_id: int
    name: str
    description: str
    protocol: str
    endpoint_url: str
    method: str
    request_headers: Dict[str, str]
    request_body: str
    timeout: int
    assertions: List[Dict]
    metadata: Dict


class TestCaseGenerator:
    """Generates test cases from protocol metadata"""

    def __init__(self, metadata_file: str, endpoint_config: Dict[str, str]):
        """
        Initialize generator

        Args:
            metadata_file: Path to protocols_metadata.json
            endpoint_config: Mapping of system names to SOAP endpoints
        """
        self.metadata_file = Path(metadata_file)
        self.endpoint_config = endpoint_config
        self.protocols = self._load_metadata()

    def _load_metadata(self) -> Dict:
        """Load protocol metadata from JSON"""
        with open(self.metadata_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _generate_soap_request_body(self, system: str, protocol_name: str,
                                    in_fields: List[Dict]) -> str:
        """Generate SOAP request XML body"""

        # Build field elements
        field_elements = []
        for field in in_fields:
            field_name = field['name']
            default_val = field['default_value'].strip()
            comment = field.get('comment', '')

            # Use default value or placeholder
            value = default_val if default_val and default_val != ' ' else f"{{${field_name}}}"
            field_elements.append(f"      <{field_name}>{value}</{field_name}>  <!-- {comment} -->")

        fields_xml = "\n".join(field_elements)

        # Generate SOAP envelope
        soap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                  xmlns:web="{system}">
   <soapenv:Header/>
   <soapenv:Body>
      <web:{protocol_name}Request>
{fields_xml}
      </web:{protocol_name}Request>
   </soapenv:Body>
</soapenv:Envelope>"""

        return soap_xml

    def _generate_assertions(self, out_fields: List[Dict]) -> List[Dict]:
        """Generate test assertions based on output fields"""
        assertions = []

        # Basic status code check
        assertions.append({
            "field": "status_code",
            "rule_type": "EXACT_MATCH",
            "expected_value": "200",
            "description": "HTTP status should be 200"
        })

        # Response body should contain protocol elements
        for field in out_fields:
            if field.get('return_type') == 'ReturnT.VAR':
                field_name = field['name']
                comment = field.get('comment', '')

                assertions.append({
                    "field": "body",
                    "rule_type": "CONTAINS",
                    "expected_value": f"<{field_name}>",
                    "description": f"Response should contain {field_name} ({comment})"
                })

        return assertions[:5]  # Limit to 5 assertions per test

    def generate_test_case(self, system: str, protocol_name: str,
                          protocol_data: Dict, suite_id: int) -> TestCase:
        """Generate a single test case"""

        in_data = protocol_data.get('in', {})
        out_data = protocol_data.get('out', {})

        if not in_data or not out_data:
            return None

        # Get endpoint
        endpoint_url = self.endpoint_config.get(system, f"http://localhost:8080/soap/{system}")

        # Generate request body
        request_body = self._generate_soap_request_body(
            system,
            protocol_name,
            in_data.get('fields', [])
        )

        # Generate assertions
        assertions = self._generate_assertions(out_data.get('fields', []))

        # Build test case
        test_case = TestCase(
            suite_id=suite_id,
            name=f"{protocol_name} - {in_data.get('description', 'Test')}",
            description=f"[{system.upper()}] {in_data.get('description', '')} / {out_data.get('description', '')}",
            protocol="SOAP",
            endpoint_url=endpoint_url,
            method="POST",
            request_headers={
                "Content-Type": "text/xml; charset=utf-8",
                "SOAPAction": protocol_name
            },
            request_body=request_body,
            timeout=30,
            assertions=assertions,
            metadata={
                "system": system,
                "protocol": protocol_name,
                "package": in_data.get('package', ''),
                "input_fields": len(in_data.get('fields', [])),
                "output_fields": len(out_data.get('fields', []))
            }
        )

        return test_case

    def generate_all_test_cases(self) -> Dict[str, List[TestCase]]:
        """Generate test cases for all protocols, organized by system"""

        all_test_cases = {}

        # Suite ID counter (will be replaced with actual IDs after suite creation)
        suite_id = 1

        for system, protocols in self.protocols.items():
            print(f"Generating test cases for {system}...")
            system_tests = []

            for protocol_name, protocol_data in protocols.items():
                test_case = self.generate_test_case(
                    system,
                    protocol_name,
                    protocol_data,
                    suite_id
                )

                if test_case:
                    system_tests.append(test_case)

            all_test_cases[system] = system_tests
            suite_id += 1

        return all_test_cases

    def save_test_cases(self, test_cases: Dict[str, List[TestCase]], output_dir: Path):
        """Save test cases to JSON files"""

        output_dir.mkdir(parents=True, exist_ok=True)

        # Save by system
        for system, cases in test_cases.items():
            system_file = output_dir / f"test_cases_{system}.json"

            cases_data = [asdict(tc) for tc in cases]

            with open(system_file, 'w', encoding='utf-8') as f:
                json.dump(cases_data, f, indent=2, ensure_ascii=False)

            print(f"  ✅ Saved {len(cases)} test cases to: {system_file.name}")

        # Save combined
        all_cases_file = output_dir / "test_cases_all.json"
        all_cases_data = {}
        for system, cases in test_cases.items():
            all_cases_data[system] = [asdict(tc) for tc in cases]

        with open(all_cases_file, 'w', encoding='utf-8') as f:
            json.dump(all_cases_data, f, indent=2, ensure_ascii=False)

        print(f"  ✅ Saved combined file to: {all_cases_file.name}")


def main():
    """Main execution"""

    # Configuration
    metadata_file = "/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/test_data/protocols_metadata.json"
    output_dir = Path("/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/test_data/test_cases")

    # Endpoint configuration
    endpoint_config = {
        "nstepw": "http://localhost:8081/flux-fly/NstepwService/NstepwWeb",
        "genesis": "http://localhost:8081/flux-fly/GenesisService/GenesisWeb",
        "icis": "http://localhost:8081/flux-fly/IcisService/IcisWeb",
        "nstepc": "http://localhost:8081/flux-fly/NstepcService/NstepcWeb",
        "kpop": "http://localhost:8081/flux-fly/KpopService/KpopWeb",
        "ktcard": "http://localhost:8081/flux-fly/KtcardService/KtcardWeb",
        "mars": "http://localhost:8081/flux-fly/MarsService/MarsWeb",
        "mns": "http://localhost:8081/flux-fly/MnsService/MnsWeb",
        "ikc": "http://localhost:8081/flux-fly/IkcService/IkcWeb",
        "gcams": "http://localhost:8081/flux-fly/GcamsService/GcamsWeb",
        "gprom": "http://localhost:8081/flux-fly/GpromService/GpromWeb",
        "isc": "http://localhost:8081/flux-fly/IscService/IscWeb",
        "ktcom": "http://localhost:8081/flux-fly/KtcomService/KtcomWeb",
        "neoss": "http://localhost:8081/flux-fly/NeossService/NeossWeb",
    }

    # Generate test cases
    generator = TestCaseGenerator(metadata_file, endpoint_config)

    print("Generating test cases from protocol metadata...\n")
    test_cases = generator.generate_all_test_cases()

    # Print summary
    print(f"\n{'='*60}")
    total_tests = sum(len(cases) for cases in test_cases.values())
    print(f"Total test cases generated: {total_tests}")
    print(f"{'='*60}\n")

    for system, cases in sorted(test_cases.items(), key=lambda x: len(x[1]), reverse=True):
        print(f"  {system:15} {len(cases):3} test cases")

    # Save to files
    print(f"\n{'='*60}")
    print("Saving test cases...")
    print(f"{'='*60}\n")
    generator.save_test_cases(test_cases, output_dir)

    print(f"\n✅ Test case generation complete!")


if __name__ == "__main__":
    main()
