# near-intents-1click-experiment

본 저장소는 NEAR Intents 1Click API를 이용한 크로스체인 스왑 실험 및 거래 데이터 수집용 Python 코드를 제공한다. Public, Confidential Basic, Confidential Advanced 모드를 선택할 수 있다.

## 실행 환경 및 사전 준비

- Python 3.13
- requests 2.34.2
- NEAR Intents Partner JWT (Distribution Channel)
- Source 및 Destination Blockchain에 대응하는 지갑
- 전송할 자산 및 네트워크 수수료에 필요한 자산

## 설치 및 실행

저장소를 다운로드한 뒤 해당 폴더에서 다음 명령을 실행한다.

```bash
python -m pip install -r requirements.txt
```

`near_inter_test.py` 상단의 `PARTNER_JWT` 변수에 본인이 발급받은 JWT 값을 입력한다.

```python
PARTNER_JWT = "여기에_발급받은_JWT_입력"
```

실제 JWT가 포함된 파일은 GitHub에 다시 업로드하지 않는다.

```bash
python near_inter_test.py
```

터미널의 안내에 따라 Source/Destination Blockchain 및 Token, 스왑 수량, 실험 모드, 환불 주소와 수신 주소를 입력한다.

Quote 응답을 확인한 뒤, 선택한 네트워크·토큰·수량·입금 주소·수신 주소·환불 주소·Deadline 및 필요한 Memo/Tag가 올바른지 확인하고 자신의 지갑에서 직접 자산을 전송한다. 전송 후 Source TX hash를 입력하거나 Enter를 눌러 제출을 생략할 수 있다. 본 코드는 지갑 개인키를 사용하거나 트랜잭션을 직접 서명·전송하지 않는다.

## 실험 결과

실행 시 작업 디렉터리에 UTC 시각 및 실험 모드가 포함된 JSON 파일이 생성된다. 지원 토큰 목록, Quote 응답, TX hash 제출 응답(제출 성공 시), 상태 조회 이력 및 종료 상태 도달 시 최종 응답이 저장된다.

지원 자산 목록에 포함되어 있어도 실제 거래 가능 여부는 Quote 응답에 따라 결정된다. 현재 코드는 지갑 주소 형식을 검증하지 않으며, 상태 모니터링에 별도의 전체 시간 제한이 없다.

핵심 함수별 설명, 상세 실험 수행 방법 및 결과 데이터 해석은 과제 보고서의 NEAR Intents 1Click API 실험 코드 부록을 참고한다.
