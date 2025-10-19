#!/usr/bin/env python3
"""
WSDL 기반 SOAP 요청 수정 스크립트

Zeep을 사용해서 실제 WSDL에서 올바른 SOAP 요청 형식을 가져와서
테스트 케이스의 protocol_config를 업데이트합니다.
"""

import asyncio
import sys
from pathlib import Path

# Backend path 추가
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from sqlalchemy import select
from zeep import AsyncClient
from zeep.transports import AsyncTransport
import httpx

from app.database import AsyncSessionLocal
from app.models.test_case import TestCase


# 시스템별 WSDL URL 매핑
WSDL_URLS = {
    "nstepw": "http://localhost:8081/flux-fly/NstepwService/NstepwWeb?wsdl",
    "genesis": "http://localhost:8081/flux-fly/GenesisService/GenesisWeb?wsdl",
    "icis": "http://localhost:8081/flux-fly/IcisService/IcisWeb?wsdl",
    "nstepc": "http://localhost:8081/flux-fly/NstepcService/NstepcWeb?wsdl",
    "kpop": "http://localhost:8081/flux-fly/KpopService/KpopWeb?wsdl",
    "ktcard": "http://localhost:8081/flux-fly/KtcardService/KtcardWeb?wsdl",
    "mars": "http://localhost:8081/flux-fly/MarsService/MarsWeb?wsdl",
    "mns": "http://localhost:8081/flux-fly/MnsService/MnsWeb?wsdl",
    "ikc": "http://localhost:8081/flux-fly/IkcService/IkcWeb?wsdl",
}

# 프로토콜 코드를 operation 이름으로 변환
def get_operation_name(protocol_code: str) -> str:
    """
    프로토콜 코드를 WSDL operation 이름으로 변환
    예: MA0001 -> IVR_MA0001_IF
    """
    return f"IVR_{protocol_code}_IF"


async def get_wsdl_operation_schema(wsdl_url: str, operation_name: str):
    """WSDL에서 operation의 입력 스키마를 가져옵니다"""
    try:
        http_client = httpx.AsyncClient(timeout=30)
        transport = AsyncTransport(client=http_client)

        client = AsyncClient(wsdl_url, transport=transport)

        # Operation 찾기
        binding = list(client.wsdl.bindings.values())[0]

        for op_name, operation in binding.type.operations.items():
            if op_name == operation_name:
                # Input message의 body part 가져오기
                input_msg = operation.input
                body_part = input_msg.body

                # Element type 가져오기
                if body_part and len(body_part) > 0:
                    element = body_part[0]
                    element_type = element.type

                    # 필드 정보 추출
                    fields = {}
                    if hasattr(element_type, 'elements'):
                        for field_element in element_type.elements:
                            field_name = field_element[0]  # 필드 이름
                            field_type = field_element[1].type  # 필드 타입
                            fields[field_name] = {
                                'type': str(field_type),
                                'required': field_element[1].min_occurs > 0
                            }

                    await client.transport.close()
                    return {
                        'namespace': element.qname.namespace,
                        'element_name': element.qname.localname,
                        'fields': fields
                    }

        await client.transport.close()
        return None

    except Exception as e:
        print(f"  ⚠️  WSDL 조회 실패 ({operation_name}): {e}")
        return None


def generate_soap_request(schema: dict, protocol_code: str) -> str:
    """WSDL 스키마 기반으로 SOAP 요청 XML 생성"""
    namespace = schema['namespace']
    element_name = schema['element_name']
    fields = schema['fields']

    # 네임스페이스 prefix 결정
    ns_prefix = "tns"

    # 필드 XML 생성
    field_elements = []

    # 표준 필드들에 대한 기본값
    standard_values = {
        'CallKey': '20251015143000001',
        'IvrSysNo': '01',
        'Trmsdttm': '20251015143000',
        'IvrDnisNo': '15881234',
        'IvrSvcCode': 'TEST',
        'CID': '01012345678',
        'TelNum': '01012345678',
        'CustNo': '1234567890',
        'CustRno': '1234567890',
        'ProdCode': 'TEST01',
        'SvcMgmNo': '1234567890',
    }

    for field_name, field_info in fields.items():
        # 기본값이 있으면 사용, 없으면 placeholder
        value = standard_values.get(field_name, f'TEST_{field_name}')
        field_elements.append(f"      <{field_name}>{value}</{field_name}>")

    fields_xml = "\n".join(field_elements)

    # SOAP Envelope 생성
    soap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                  xmlns:{ns_prefix}="{namespace}">
   <soapenv:Header/>
   <soapenv:Body>
      <{ns_prefix}:{element_name}>
{fields_xml}
      </{ns_prefix}:{element_name}>
   </soapenv:Body>
</soapenv:Envelope>"""

    return soap_xml


async def update_test_case(test_case: TestCase, schema: dict) -> bool:
    """테스트 케이스의 SOAP 요청을 업데이트"""
    try:
        protocol_code = test_case.protocol_config.get('soap_action', '')
        if not protocol_code:
            # metadata에서 가져오기
            protocol_code = test_case.protocol_config.get('metadata', {}).get('protocol', '')

        # SOAP 요청 생성
        soap_body = generate_soap_request(schema, protocol_code)

        # protocol_config 업데이트
        test_case.protocol_config['body'] = soap_body

        return True

    except Exception as e:
        print(f"    ❌ 업데이트 실패: {e}")
        return False


async def fix_system_soap_requests(system: str):
    """특정 시스템의 모든 테스트 케이스 SOAP 요청 수정"""

    wsdl_url = WSDL_URLS.get(system.lower())
    if not wsdl_url:
        print(f"⚠️  {system.upper()}: WSDL URL 없음")
        return

    print(f"\n{'='*70}")
    print(f"{system.upper()} 시스템 SOAP 요청 수정")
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
            return

        print(f"  찾은 테스트 케이스: {len(test_cases)}개")

        # 각 테스트 케이스 처리
        updated = 0
        failed = 0

        for tc in test_cases:
            protocol_code = tc.protocol_config.get('soap_action', '')
            operation_name = get_operation_name(protocol_code)

            # WSDL에서 스키마 가져오기
            schema = await get_wsdl_operation_schema(wsdl_url, operation_name)

            if schema:
                if await update_test_case(tc, schema):
                    updated += 1
                    print(f"  ✅ {protocol_code} 업데이트 완료")
                else:
                    failed += 1
            else:
                failed += 1
                print(f"  ❌ {protocol_code} 스키마 없음")

        # 변경사항 저장
        await db.commit()

        print(f"\n  📊 결과: {updated}개 업데이트, {failed}개 실패")


async def fix_all_soap_requests():
    """모든 시스템의 SOAP 요청 수정"""

    print("\n" + "="*70)
    print("WSDL 기반 SOAP 요청 수정 시작")
    print("="*70)

    systems = ["mars", "mns", "nstepw", "genesis", "icis", "nstepc", "kpop", "ktcard", "ikc"]

    for system in systems:
        try:
            await fix_system_soap_requests(system)
        except Exception as e:
            print(f"\n❌ {system.upper()} 처리 중 오류: {e}")

    print("\n" + "="*70)
    print("SOAP 요청 수정 완료!")
    print("="*70)


if __name__ == "__main__":
    asyncio.run(fix_all_soap_requests())
