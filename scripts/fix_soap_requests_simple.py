#!/usr/bin/env python3
"""
SOAP 요청 간단 수정 스크립트

Zeep 없이 직접 SOAP 요청을 올바른 형식으로 업데이트합니다.
"""

import asyncio
import sys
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

# 표준 필드들에 대한 기본값
STANDARD_VALUES = {
    'CallKey': '20251015143000001',
    'IvrSysNo': '01',
    'Trmsdttm': '20251015143000',
    'IvrDnisNo': '15881234',
    'IvrSvcCode': 'TEST',
    'CID': '01012345678',
    'TelNum': '01012345678',
    'CustNo': '1234567890',
    'CustRno': '1234567890',
    'CustRnoType': '1',
    'ProdCode': 'TEST01',
    'SvcMgmNo': '1234567890',
}

# 시스템별 필수 필드 (WSDL 기준)
SYSTEM_FIELDS = {
    "ikc": ['CallKey', 'IvrSysNo', 'Trmsdttm', 'IvrDnisNo', 'IvrSvcCode', 'CID', 'CustRnoType', 'CustRno'],
    "mars": ['CallKey', 'IvrSysNo', 'Trmsdttm', 'IvrDnisNo', 'TelNum'],
    "mns": ['CallKey', 'IvrSysNo', 'Trmsdttm', 'IvrDnisNo', 'TelNum'],
}


def generate_soap_request(protocol_code: str, namespace: str, field_names: list) -> str:
    """올바른 형식의 SOAP 요청 생성"""
    operation_name = f"IVR_{protocol_code}_IF"

    # 필드 XML 생성
    field_elements = []
    for field_name in field_names:
        value = STANDARD_VALUES.get(field_name, f'TEST_{field_name}')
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


async def fix_system_soap_requests(system: str):
    """특정 시스템의 모든 테스트 케이스 SOAP 요청 수정"""

    namespace = NAMESPACES.get(system.lower())
    if not namespace:
        print(f"⚠️  {system.upper()}: Namespace 없음")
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

        for tc in test_cases:
            try:
                protocol_code = tc.protocol_config.get('soap_action', '')
                if not protocol_code:
                    protocol_code = tc.protocol_config.get('metadata', {}).get('protocol', '')

                # 시스템별 필수 필드 가져오기 (WSDL 기준)
                field_names = SYSTEM_FIELDS.get(system.lower(),
                    ['CallKey', 'IvrSysNo', 'Trmsdttm', 'IvrDnisNo', 'TelNum']  # 기본값
                )

                # SOAP 요청 생성
                soap_body = generate_soap_request(protocol_code, namespace, field_names)

                # protocol_config 업데이트
                tc.protocol_config['body'] = soap_body
                tc.protocol_config['headers']['SOAPAction'] = ""  # WSDL의 soapAction=""에 맞춤
                flag_modified(tc, 'protocol_config')  # SQLAlchemy에 변경 알림

                updated += 1
                print(f"  ✅ {protocol_code} 업데이트 완료")

            except Exception as e:
                print(f"  ❌ {tc.protocol_config.get('soap_action', 'Unknown')} 업데이트 실패: {e}")

        # 변경사항 저장
        await db.commit()

        print(f"\n  📊 결과: {updated}개 업데이트")


async def fix_all_soap_requests():
    """모든 시스템의 SOAP 요청 수정"""

    print("\n" + "="*70)
    print("SOAP 요청 수정 시작")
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
    import sys
    if len(sys.argv) > 1:
        # 특정 시스템만 처리
        systems_to_fix = sys.argv[1].split(',')

        async def fix_selected():
            for system in systems_to_fix:
                await fix_system_soap_requests(system.strip())

        asyncio.run(fix_selected())
    else:
        # 모든 시스템 처리
        asyncio.run(fix_all_soap_requests())
