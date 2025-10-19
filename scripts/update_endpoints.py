#!/usr/bin/env python3
"""
Update test case endpoints with real URLs
"""
import sqlite3
import json
from pathlib import Path

# Endpoint mapping
ENDPOINT_MAP = {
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

def update_endpoints():
    """Update all test case endpoints"""
    db_path = Path(__file__).parent.parent / "backend" / "test_platform.db"

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    try:
        # Get all test suites with their system names
        cursor.execute("""
            SELECT id, name, tags
            FROM test_suites
            ORDER BY id
        """)
        suites = cursor.fetchall()

        total_updated = 0

        for suite_id, suite_name, tags in suites:
            # Extract system name from suite name or tags
            system_name = None
            for key in ENDPOINT_MAP.keys():
                if key.upper() in suite_name.upper():
                    system_name = key
                    break

            if not system_name:
                print(f"⚠️  Skipping suite {suite_id}: {suite_name} (no matching system)")
                continue

            endpoint_url = ENDPOINT_MAP[system_name]

            # Get test cases for this suite
            cursor.execute("""
                SELECT id, name, protocol_config
                FROM test_cases
                WHERE suite_id = ?
            """, (suite_id,))

            cases = cursor.fetchall()
            updated_count = 0

            for case_id, case_name, protocol_config_json in cases:
                # Parse JSON
                protocol_config = json.loads(protocol_config_json)

                # Update endpoint_url
                old_url = protocol_config.get('endpoint_url', '')
                protocol_config['endpoint_url'] = endpoint_url

                # Save back to database
                cursor.execute("""
                    UPDATE test_cases
                    SET protocol_config = ?
                    WHERE id = ?
                """, (json.dumps(protocol_config), case_id))

                updated_count += 1

            conn.commit()
            total_updated += updated_count
            print(f"✅ {suite_name}: {updated_count} cases → {endpoint_url}")

        print(f"\n📊 Total updated: {total_updated} test cases")

    finally:
        conn.close()

if __name__ == "__main__":
    print("=" * 60)
    print("Updating Test Case Endpoints")
    print("=" * 60)
    update_endpoints()
    print("=" * 60)
    print("✅ Done!")
