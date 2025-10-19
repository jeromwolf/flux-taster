#!/usr/bin/env python3
"""
실제 프로토콜 필드를 사용한 SOAP 요청 수정 스크립트
"""

import asyncio
import sys
import json
from pathlib import Path

# Backend path 추가
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from app.database import AsyncSessionLocal
from app.models.test_case import TestCase


# 시스템별 네임스페이스 매핑
NAMESPACES = {
    "nstepw": "http://ws.nstepw.ipcc.com/",
    "genesis": "http://ws.genesis.ipcc.com/",
    "icis": "http://ws.icis.ipcc.com/",
    "nstepc": "http://ws.nstepc.ipcc.com/",
    "kpop": "http://ws.kpop.ipcc.com/",
    "ktcard": "http://ws.ktcard.ipcc.com/",
    "mars": "http://ws.mars.ipcc.com/",
    "mns": "http://ws.mns.ipcc.com/",
    "ikc": "http://ws.ikc.ipcc.com/",
}


def load_protocol_metadata():
    """프로토콜 메타데이터 로드"""
    metadata_file = Path(__file__).parent.parent / "test_data" / "protocols_metadata.json"
    with open(metadata_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def generate_soap_request(protocol_code: str, namespace: str, fields: list) -> str:
    """실제 필드를 사용한 SOAP 요청 생성"""
    operation_name = f"IVR_{protocol_code}_IF"

    # 공통 헤더 필드 (항상 먼저)
    common_fields = {
        'CallKey': '20251017143000001',
        'IvrSysNo': '01',
        'Trmsdttm': '20251017143000',
        'IvrDnisNo': '1588',
        'IvrSvcCode': protocol_code,
        'CID': '01012345678',
    }

    # 필드 XML 생성
    field_elements = []

    # 공통 헤더 먼저 추가
    for field_name, value in common_fields.items():
        field_elements.append(f"      <{field_name}>{value}</{field_name}>")

    # 비즈니스 필드 추가 (실제 필드 사용)
    for field in fields:
        field_name = field['name']

        # 공통 헤더와 중복되면 스킵
        if field_name in common_fields:
            continue

        # default_value가 공백이면 테스트용 값 사용
        default_val = field['default_value'].strip()
        if not default_val:
            # 필드 타입에 따라 적절한 테스트 값 생성
            if 'date' in field_name.lower() or 'dttm' in field_name.lower():
                value = '20251017'
            elif 'time' in field_name.lower():
                value = '143000'
            elif 'tel' in field_name.lower() or 'phone' in field_name.lower():
                value = '01012345678'
            elif 'rno' in field_name.lower():
                value = '1234567890'
            else:
                value = 'TEST'
        else:
            value = default_val

        field_elements.append(f"      <{field_name}>{value}</{field_name}>")

    fields_xml = "\n".join(field_elements)

    # SOAP Envelope 생성
    soap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                  xmlns:tns="{namespace}">
   <soapenv:Header/>
   <soapenv:Body>
      <tns:{operation_name}>
{fields_xml}
      </tns:{operation_name}>
   </soapenv:Body>
</soapenv:Envelope>"""

    return soap_xml


async def fix_system_soap_requests(system: str, protocol_metadata: dict):
    """특정 시스템의 SOAP 요청을 실제 필드로 수정"""

    namespace = NAMESPACES.get(system.lower())
    if not namespace:
        print(f"⚠️  {system.upper()}: Namespace 없음")
        return 0

    # 시스템의 프로토콜 메타데이터 가져오기
    system_protocols = protocol_metadata.get(system.lower(), {})
    if not system_protocols:
        print(f"⚠️  {system.upper()}: 프로토콜 메타데이터 없음")
        return 0

    print(f"\n{'='*70}")
    print(f"{system.upper()} 시스템 SOAP 요청 수정 (실제 필드 사용)")
    print(f"{'='*70}")

    async with AsyncSessionLocal() as db:
        # 모든 테스트 케이스 조회 후 Python에서 필터링
        stmt = select(TestCase)
        result = await db.execute(stmt)
        all_test_cases = result.scalars().all()

        # 시스템별로 필터링
        test_cases = [
            tc for tc in all_test_cases
            if tc.protocol_config.get('metadata', {}).get('system', '').lower() == system.lower()
        ]

        if not test_cases:
            print(f"  테스트 케이스 없음")
            return 0

        print(f"  찾은 테스트 케이스: {len(test_cases)}개")

        # 각 테스트 케이스 처리
        updated = 0
        failed = 0

        for tc in test_cases:
            try:
                protocol_code = tc.protocol_config.get('soap_action', '')
                if not protocol_code:
                    protocol_code = tc.protocol_config.get('metadata', {}).get('protocol', '')

                # 프로토콜 메타데이터에서 필드 찾기
                # 프로토콜 이름이 IK0001 형태일 때, IK0001i 또는 IK0001io를 찾아야 함
                protocol_meta = None
                for proto_name, proto_data in system_protocols.items():
                    if proto_name.startswith(protocol_code):
                        if 'in' in proto_data:
                            protocol_meta = proto_data['in']
                            break

                if not protocol_meta or 'fields' not in protocol_meta:
                    print(f"  ⚠️  {protocol_code}: 필드 정보 없음")
                    failed += 1
                    continue

                fields = protocol_meta['fields']

                # SOAP 요청 생성
                soap_body = generate_soap_request(protocol_code, namespace, fields)

                # protocol_config 업데이트
                tc.protocol_config['body'] = soap_body
                tc.protocol_config['headers']['SOAPAction'] = ""  # WSDL의 soapAction=""에 맞춤
                flag_modified(tc, 'protocol_config')

                updated += 1
                print(f"  ✅ {protocol_code} ({len(fields)}개 필드)")

            except Exception as e:
                failed += 1
                print(f"  ❌ {tc.protocol_config.get('soap_action', 'Unknown')}: {e}")

        # 변경사항 저장
        await db.commit()

        print(f"\n  📊 결과: {updated}개 업데이트, {failed}개 실패")
        return updated


async def fix_selected_systems(systems: list):
    """선택한 시스템들의 SOAP 요청 수정"""

    print("\n" + "="*70)
    print("실제 필드 기반 SOAP 요청 수정")
    print("="*70)

    # 프로토콜 메타데이터 로드
    protocol_metadata = load_protocol_metadata()

    total_updated = 0
    for system in systems:
        try:
            updated = await fix_system_soap_requests(system, protocol_metadata)
            total_updated += updated
        except Exception as e:
            print(f"\n❌ {system.upper()} 처리 중 오류: {e}")

    print("\n" + "="*70)
    print(f"완료! 총 {total_updated}개 테스트 케이스 업데이트")
    print("="*70)


if __name__ == "__main__":
    # 처리할 시스템 지정 (명령행 인자로 받거나 기본값 사용)
    if len(sys.argv) > 1:
        systems = sys.argv[1:]
    else:
        # 기본: 작은 시스템부터
        systems = ["ikc"]

    asyncio.run(fix_selected_systems(systems))
