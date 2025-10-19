#!/usr/bin/env python3
"""
SOAP Protocol Parser
Parses NW001-NW048 Java protocol files and extracts metadata
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Optional


class ProtocolParser:
    def __init__(self, flux_fly_path: str):
        self.flux_fly_path = Path(flux_fly_path)
        self.io_path = self.flux_fly_path / "src/main/java/com/ipcc/nstepw/io"
        self.logic_path = self.flux_fly_path / "src/main/java/com/ipcc/nstepw/logic"

    def parse_enum_fields(self, java_content: str) -> List[Dict]:
        """Parse enum field definitions from Java file"""
        fields = []

        # Pattern to match enum field definitions
        # Example: TrmsCode   ( 1, 1, "4", AlignF.LEFT, PaddingF.SPACE ) ,	//	서비스구분코드
        pattern = r'(\w+)\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*"([^"]*)"[^)]*\)\s*[,;]\s*//\s*(.+)'

        matches = re.finditer(pattern, java_content)

        for match in matches:
            field_name = match.group(1)
            field_seq = int(match.group(2))
            field_size = int(match.group(3))
            default_value = match.group(4)
            description = match.group(5).strip()

            fields.append({
                "name": field_name,
                "sequence": field_seq,
                "size": field_size,
                "default_value": default_value,
                "description": description
            })

        return sorted(fields, key=lambda x: x["sequence"])

    def parse_protocol_file(self, protocol_num: str, direction: str) -> Optional[Dict]:
        """Parse a single protocol file (in or out)"""
        filename = f"NW{protocol_num}{direction}.java"
        filepath = self.io_path / filename

        if not filepath.exists():
            return None

        try:
            content = filepath.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            try:
                content = filepath.read_text(encoding='euc-kr')
            except:
                print(f"Warning: Could not read {filename}")
                return None

        # Extract class comment (description)
        desc_pattern = r'/\*\*\s*\n\s*\*\s*(.+?)\s*\n'
        desc_match = re.search(desc_pattern, content)
        description = desc_match.group(1) if desc_match else ""

        # Parse fields
        fields = self.parse_enum_fields(content)

        return {
            "protocol": f"NW{protocol_num}",
            "direction": direction,
            "description": description,
            "fields": fields,
            "total_length": sum(f["size"] for f in fields)
        }

    def parse_logic_file(self, protocol_num: str) -> Optional[Dict]:
        """Parse logic file to extract service information"""
        filename = f"IVR_NW{protocol_num}.java"
        filepath = self.logic_path / filename

        if not filepath.exists():
            return None

        try:
            content = filepath.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            try:
                content = filepath.read_text(encoding='euc-kr')
            except:
                print(f"Warning: Could not read {filename}")
                return None

        # Extract class comment
        desc_pattern = r'/\*\*\s*\n\s*\*\s*(.+?)\s*\n'
        desc_match = re.search(desc_pattern, content)
        service_name = desc_match.group(1) if desc_match else ""

        return {
            "service_name": service_name,
            "class_name": f"IVR_NW{protocol_num}"
        }

    def parse_all_protocols(self) -> Dict:
        """Parse all NW protocols (001-048)"""
        protocols = {}

        for num in range(1, 49):
            protocol_num = f"{num:03d}"

            # Parse in/out files
            protocol_in = self.parse_protocol_file(protocol_num, "in")
            protocol_out = self.parse_protocol_file(protocol_num, "out")
            logic_info = self.parse_logic_file(protocol_num)

            if protocol_in or protocol_out:
                protocol_key = f"NW{protocol_num}"
                protocols[protocol_key] = {
                    "protocol_id": protocol_key,
                    "input": protocol_in,
                    "output": protocol_out,
                    "logic": logic_info,
                    "service_name": logic_info["service_name"] if logic_info else ""
                }

                print(f"✓ Parsed {protocol_key}: {protocols[protocol_key]['service_name']}")

        return protocols

    def save_to_json(self, protocols: Dict, output_file: str):
        """Save parsed protocols to JSON file"""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(protocols, f, ensure_ascii=False, indent=2)

        print(f"\n✅ Saved protocol metadata to: {output_path}")

    def generate_summary(self, protocols: Dict):
        """Generate summary statistics"""
        total = len(protocols)
        with_input = sum(1 for p in protocols.values() if p["input"])
        with_output = sum(1 for p in protocols.values() if p["output"])
        with_logic = sum(1 for p in protocols.values() if p["logic"])

        print(f"\n{'='*60}")
        print(f"Protocol Parsing Summary")
        print(f"{'='*60}")
        print(f"Total Protocols: {total}")
        print(f"With Input Spec: {with_input}")
        print(f"With Output Spec: {with_output}")
        print(f"With Logic Class: {with_logic}")
        print(f"{'='*60}\n")


def main():
    # Path to flux-fly project
    flux_fly_path = "/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-fly"

    # Output path
    output_file = "/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/data/protocols_metadata.json"

    print("Starting SOAP Protocol Parser...")
    print(f"Source: {flux_fly_path}")
    print(f"Output: {output_file}\n")

    parser = ProtocolParser(flux_fly_path)
    protocols = parser.parse_all_protocols()
    parser.generate_summary(protocols)
    parser.save_to_json(protocols, output_file)

    print("✅ Protocol parsing complete!")


if __name__ == "__main__":
    main()
