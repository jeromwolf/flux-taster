#!/usr/bin/env python3
"""
WSDL에서 직접 파싱하여 올바른 SOAP 테스트 케이스 생성
"""

import asyncio
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import requests
from typing import Dict, List, Tuple

# Backend path 추가
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from app.database import AsyncSessionLocal
from app.models.test_case import TestCase


# 시스템별 WSDL URL 및 네임스페이스
SYSTEMS = {
    "nstepw": {
        "wsdl_url": "http://localhost:8081/flux-fly/NstepwService/NstepwWeb?wsdl",
        "namespace": "http://ws.nstepw.ipcc.com/",
    },
    "genesis": {
        "wsdl_url": "http://localhost:8081/flux-fly/GenesisService/GenesisWeb?wsdl",
        "namespace": "http://ws.genesis.ipcc.com/",
    },
    "icis": {
        "wsdl_url": "http://localhost:8081/flux-fly/IcisService/IcisWeb?wsdl",
        "namespace": "http://ws.icis.ipcc.com/",
    },
    "mars": {
        "wsdl_url": "http://localhost:8081/flux-fly/MarsService/MarsWeb?wsdl",
        "namespace": "http://ws.mars.ipcc.com/",
    },
    "mns": {
        "wsdl_url": "http://localhost:8081/flux-fly/MnsService/MnsWeb?wsdl",
        "namespace": "http://ws.mns.ipcc.com/",
    },
    "ikc": {
        "wsdl_url": "http://localhost:8081/flux-fly/IkcService/IkcWeb?wsdl",
        "namespace": "http://ws.ikc.ipcc.com/",
    },
    "gcams": {
        "wsdl_url": "http://localhost:8081/flux-fly/GcamsService/GcamsWeb?wsdl",
        "namespace": "http://ws.gcams.ipcc.com/",
    },
    "kpop": {
        "wsdl_url": "http://localhost:8081/flux-fly/KpopService/KpopWeb?wsdl",
        "namespace": "http://ws.kpop.ipcc.com/",
    },
    "ktcard": {
        "wsdl_url": "http://localhost:8081/flux-fly/KtcardService/KtcardWeb?wsdl",
        "namespace": "http://ws.ktcard.ipcc.com/",
    },
    "nstepc": {
        "wsdl_url": "http://localhost:8081/flux-fly/NstepcService/NstepcWeb?wsdl",
        "namespace": "http://ws.nstepc.ipcc.com/",
    },
}


def fetch_wsdl(url: str) -> str:
    """WSDL 다운로드"""
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.text


def parse_wsdl_operations(wsdl_content: str) -> Dict[str, List[str]]:
    """
    WSDL에서 모든 operation과 해당 input 타입의 필드 목록 추출

    Returns:
        {
            "IVR_NW001_IF": ["CallKey", "IvrSysNo", "Trmsdttm", ...],
            ...
        }
    """
    # XML 네임스페이스 정의
    ns = {
        'xs': 'http://www.w3.org/2001/XMLSchema',
        'tns': '',  # 각 WSDL마다 다름
    }

    root = ET.fromstring(wsdl_content)

    # targetNamespace 찾기
    target_ns = root.get('targetNamespace')
    ns['tns'] = target_ns

    operations = {}

    # complexType 정의 찾기
    for complex_type in root.findall('.//xs:complexType', ns):
        type_name = complex_type.get('name')

        # IVR_로 시작하고 _IF로 끝나는 타입만 (입력 메시지)
        if type_name and type_name.startswith('IVR_') and type_name.endswith('_IF'):
            # sequence 내의 element들 추출
            fields = []
            sequence = complex_type.find('.//xs:sequence', ns)
            if sequence is not None:
                for element in sequence.findall('xs:element', ns):
                    field_name = element.get('name')
                    if field_name:
                        fields.append(field_name)

            operations[type_name] = fields

    return operations


def generate_soap_request(operation_name: str, namespace: str, fields: List[str]) -> str:
    """WSDL 필드 순서에 맞춰 SOAP 요청 생성"""

    # 필드별 샘플 값 생성
    field_values = []
    for field_name in fields:
        # 필드 타입에 따라 적절한 테스트 값 생성
        if field_name == 'CallKey':
            value = '20251017143000001'
        elif field_name == 'IvrSysNo':
            value = '01'
        elif field_name == 'Trmsdttm':
            value = '20251017143000'
        elif field_name == 'IvrDnisNo':
            value = '1588'
        elif field_name == 'IvrSvcCode':
            # operation_name에서 프로토콜 코드 추출 (IVR_NW001_IF -> NW001)
            value = operation_name.replace('IVR_', '').replace('_IF', '')
        elif field_name == 'CID':
            value = '01012345678'
        elif field_name == 'SrcSysInfo':
            # LIVR_GCRC_PAY0001 형식으로 생성
            protocol_code = operation_name.replace('IVR_', '').replace('_IF', '')
            value = f'LIVR_GCRC_{protocol_code}'
        elif field_name == 'CustTelNum':
            value = '01012345678'
        elif field_name == 'CustVSSN':
            value = 'TEST'
        elif field_name == 'CurrAgoMonth':
            value = '0026'
        elif field_name == 'Change_Pay':
            value = '0026'
        elif 'date' in field_name.lower() or 'dttm' in field_name.lower():
            value = '20251017'
        elif 'time' in field_name.lower():
            value = '143000'
        elif 'tel' in field_name.lower() or 'phone' in field_name.lower():
            value = '01012345678'
        elif 'rno' in field_name.lower():
            value = '1234567890'
        elif 'code' in field_name.lower():
            value = '01'
        elif 'no' in field_name.lower() or 'num' in field_name.lower():
            value = 'TEST123'
        else:
            value = 'TEST'

        field_values.append((field_name, value))

    # 필드 XML 생성
    fields_xml = '\n'.join([f'      <{name}>{value}</{name}>' for name, value in field_values])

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


async def update_test_cases_from_wsdl(system: str, system_config: dict):
    """특정 시스템의 테스트 케이스를 WSDL 기반으로 업데이트"""

    print(f"\n{'='*70}")
    print(f"{system.upper()} 시스템 - WSDL 기반 업데이트")
    print(f"{'='*70}")

    try:
        # WSDL 다운로드
        print(f"  WSDL 다운로드 중: {system_config['wsdl_url']}")
        wsdl_content = fetch_wsdl(system_config['wsdl_url'])

        # operation 파싱
        operations = parse_wsdl_operations(wsdl_content)
        print(f"  찾은 operation: {len(operations)}개")

        # 데이터베이스에서 해당 시스템의 테스트 케이스 조회
        async with AsyncSessionLocal() as db:
            stmt = select(TestCase)
            result = await db.execute(stmt)
            all_test_cases = result.scalars().all()

            # 시스템별로 필터링
            test_cases = [
                tc for tc in all_test_cases
                if tc.protocol_config.get('metadata', {}).get('system', '').lower() == system.lower()
            ]

            if not test_cases:
                print(f"  ⚠️  테스트 케이스 없음")
                return 0

            print(f"  테스트 케이스: {len(test_cases)}개")

            updated = 0
            failed = 0

            for tc in test_cases:
                try:
                    protocol_code = tc.protocol_config.get('soap_action', '')
                    if not protocol_code:
                        protocol_code = tc.protocol_config.get('metadata', {}).get('protocol', '')

                    operation_name = f"IVR_{protocol_code}_IF"

                    # WSDL에서 해당 operation 찾기
                    if operation_name not in operations:
                        print(f"  ⚠️  {protocol_code}: WSDL에 operation 없음")
                        failed += 1
                        continue

                    fields = operations[operation_name]

                    # SOAP 요청 생성
                    soap_body = generate_soap_request(
                        operation_name,
                        system_config['namespace'],
                        fields
                    )

                    # protocol_config 업데이트
                    tc.protocol_config['body'] = soap_body
                    tc.protocol_config['headers']['SOAPAction'] = ""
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

    except Exception as e:
        print(f"  ❌ 오류: {e}")
        return 0


async def update_all_systems(system_names: List[str]):
    """선택한 시스템들의 테스트 케이스를 WSDL 기반으로 업데이트"""

    print("\n" + "="*70)
    print("WSDL 기반 SOAP 테스트 케이스 업데이트")
    print("="*70)

    total_updated = 0
    for system_name in system_names:
        if system_name.lower() not in SYSTEMS:
            print(f"\n⚠️  {system_name}: 알 수 없는 시스템")
            continue

        system_config = SYSTEMS[system_name.lower()]
        updated = await update_test_cases_from_wsdl(system_name.lower(), system_config)
        total_updated += updated

    print("\n" + "="*70)
    print(f"완료! 총 {total_updated}개 테스트 케이스 업데이트")
    print("="*70)


if __name__ == "__main__":
    # 처리할 시스템 지정
    if len(sys.argv) > 1:
        systems = sys.argv[1:]
    else:
        # 기본: 모든 시스템
        systems = list(SYSTEMS.keys())

    asyncio.run(update_all_systems(systems))
