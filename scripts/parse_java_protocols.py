#!/usr/bin/env python3
"""
SOAP Protocol Parser for Flux-Fly Java Code

Parses Java enum files (in/out) and extracts protocol metadata
for automatic test case generation.
"""

import os
import re
import json
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class ProtocolField:
    """Represents a single field in a protocol"""
    name: str
    field_seq: int
    field_size: int
    default_value: str
    align: Optional[str] = None
    padding: Optional[str] = None
    return_type: Optional[str] = None
    comment: Optional[str] = None


@dataclass
class ProtocolDefinition:
    """Complete protocol definition with all fields"""
    protocol_name: str
    direction: str  # 'in' or 'out'
    package: str
    description: str
    fields: List[ProtocolField]
    system: str  # e.g., 'nstepw', 'icis', etc.


class JavaProtocolParser:
    """Parses Java enum protocol files"""

    # Pattern to match enum field definition (4-6 parameters)
    FIELD_PATTERN = re.compile(
        r'(\w+)\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*"([^"]*)"\s*,\s*([^,\)]+)(?:,\s*([^,\)]+))?(?:,\s*([^)]+))?\s*\)\s*(?:,|;)\s*(?://\s*(.*))?'
    )

    # Pattern to extract package
    PACKAGE_PATTERN = re.compile(r'package\s+([\w.]+);')

    # Pattern to extract class javadoc
    JAVADOC_PATTERN = re.compile(r'/\*\*\s*\n\s*\*\s*([^\n]+)')

    def __init__(self, flux_fly_path: str):
        self.flux_fly_path = Path(flux_fly_path)
        self.ipcc_path = self.flux_fly_path / "src/main/java/com/ipcc"

    def parse_file(self, file_path: Path) -> List[ProtocolDefinition]:
        """Parse a single Java enum file (returns list to handle io files)"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Extract metadata
            package_match = self.PACKAGE_PATTERN.search(content)
            if not package_match:
                return []

            package = package_match.group(1)

            # Extract description from javadoc
            javadoc_match = self.JAVADOC_PATTERN.search(content)
            description = javadoc_match.group(1).strip() if javadoc_match else ""

            # Determine protocol name and direction
            protocol_name = file_path.stem  # e.g., 'NW001in', 'NW001out', 'NW001o', or 'NW001io'
            is_io_file = protocol_name.endswith('io')

            if protocol_name.endswith('in'):
                direction = 'in'
                base_name = protocol_name[:-2]
            elif protocol_name.endswith('out'):
                direction = 'out'
                base_name = protocol_name[:-3]
            elif protocol_name.endswith('o'):  # Support *o.java files (output only)
                direction = 'out'
                base_name = protocol_name[:-1]
            elif is_io_file:
                direction = 'io'
                base_name = protocol_name[:-2]
            else:
                # Skip special files like *inA, *inB, *out_s0, *F
                return []

            # Extract system name from package
            system = package.split('.')[2]  # com.ipcc.nstepw -> nstepw

            # Parse fields
            in_fields = []
            out_fields = []

            for match in self.FIELD_PATTERN.finditer(content):
                field_name = match.group(1)
                field_seq = int(match.group(2))
                field_size = int(match.group(3))
                default_value = match.group(4)
                param1 = match.group(5).strip() if match.group(5) else None
                param2 = match.group(6).strip() if match.group(6) else None
                param3 = match.group(7).strip() if match.group(7) else None
                comment = match.group(8).strip() if match.group(8) else None

                # Determine field structure based on parameter count
                if param3:  # 6 parameters (io format)
                    # Format: name(seq, size, default, align, padding, returnType)
                    field = ProtocolField(
                        name=field_name,
                        field_seq=field_seq,
                        field_size=field_size,
                        default_value=default_value,
                        align=param1,
                        padding=param2,
                        return_type=param3,
                        comment=comment
                    )
                    # Split into in/out based on return type
                    if 'NONE' in param3:
                        in_fields.append(field)
                    else:  # VAR, STRING, etc.
                        out_fields.append(field)

                elif direction == 'in' and param2:  # 5 parameters (in format)
                    # Format: name(seq, size, default, align, padding)
                    field = ProtocolField(
                        name=field_name,
                        field_seq=field_seq,
                        field_size=field_size,
                        default_value=default_value,
                        align=param1,
                        padding=param2,
                        comment=comment
                    )
                    in_fields.append(field)

                elif direction == 'out' and param1:  # 4 parameters (out format)
                    # Format: name(seq, size, default, returnType)
                    field = ProtocolField(
                        name=field_name,
                        field_seq=field_seq,
                        field_size=field_size,
                        default_value=default_value,
                        return_type=param1,
                        comment=comment
                    )
                    out_fields.append(field)

            # Build result list
            results = []

            if is_io_file:
                # Create both in and out definitions for io files
                if in_fields:
                    results.append(ProtocolDefinition(
                        protocol_name=base_name,
                        direction='in',
                        package=package,
                        description=description,
                        fields=in_fields,
                        system=system
                    ))
                if out_fields:
                    results.append(ProtocolDefinition(
                        protocol_name=base_name,
                        direction='out',
                        package=package,
                        description=description,
                        fields=out_fields,
                        system=system
                    ))
            else:
                # Single direction file
                fields = in_fields if direction == 'in' else out_fields
                if fields:
                    results.append(ProtocolDefinition(
                        protocol_name=base_name,
                        direction=direction,
                        package=package,
                        description=description,
                        fields=fields,
                        system=system
                    ))

            return results

        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return []

    def scan_all_protocols(self) -> Dict[str, Dict[str, ProtocolDefinition]]:
        """Scan all protocol files and organize by system and protocol"""
        protocols = {}

        # Find all 'io' directories
        for system_dir in self.ipcc_path.iterdir():
            if not system_dir.is_dir():
                continue

            io_dir = system_dir / "io"
            if not io_dir.exists():
                continue

            print(f"Scanning {system_dir.name}...")

            # Parse all Java files in io directory
            for java_file in io_dir.glob("*.java"):
                protocol_defs = self.parse_file(java_file)  # Returns list now
                for protocol_def in protocol_defs:
                    system = protocol_def.system
                    proto_name = protocol_def.protocol_name

                    if system not in protocols:
                        protocols[system] = {}

                    if proto_name not in protocols[system]:
                        protocols[system][proto_name] = {}

                    protocols[system][proto_name][protocol_def.direction] = protocol_def

        return protocols

    def generate_summary(self, protocols: Dict) -> Dict:
        """Generate summary statistics"""
        summary = {
            "total_systems": len(protocols),
            "total_protocols": 0,
            "systems": {}
        }

        for system, protos in protocols.items():
            count = len(protos)
            summary["total_protocols"] += count
            summary["systems"][system] = {
                "count": count,
                "protocols": list(protos.keys())
            }

        return summary


def main():
    """Main execution"""
    flux_fly_path = "/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-fly"
    output_dir = Path("/Users/blockmeta/Library/CloudStorage/GoogleDrive-jeromwolf@gmail.com/내 드라이브/KellyGoogleSpace/flux-taster/test_data")

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Parse all protocols
    parser = JavaProtocolParser(flux_fly_path)
    print("Scanning all protocol files...")
    protocols = parser.scan_all_protocols()

    # Generate summary
    summary = parser.generate_summary(protocols)

    print(f"\n{'='*60}")
    print(f"Total Systems: {summary['total_systems']}")
    print(f"Total Protocols: {summary['total_protocols']}")
    print(f"{'='*60}\n")

    for system, info in sorted(summary['systems'].items(), key=lambda x: x[1]['count'], reverse=True):
        print(f"  {system:15} {info['count']:3} protocols")

    # Save detailed protocol data
    output_file = output_dir / "protocols_metadata.json"

    # Convert to JSON-serializable format
    json_data = {}
    for system, protos in protocols.items():
        json_data[system] = {}
        for proto_name, directions in protos.items():
            json_data[system][proto_name] = {}
            for direction, proto_def in directions.items():
                json_data[system][proto_name][direction] = {
                    "protocol_name": proto_def.protocol_name,
                    "direction": proto_def.direction,
                    "package": proto_def.package,
                    "description": proto_def.description,
                    "system": proto_def.system,
                    "fields": [asdict(f) for f in proto_def.fields]
                }

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Protocol metadata saved to: {output_file}")

    # Save summary
    summary_file = output_dir / "protocols_summary.json"
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"✅ Summary saved to: {summary_file}")


if __name__ == "__main__":
    main()
