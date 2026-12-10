"""UCI Heart Disease (Cleveland) 도메인 이해 · 포맷/단위 검증 패키지.

모듈 구성 (데이터 흐름 순서)
    config    경로 · URL · 변수 정의
    data_io   다운로드 · 포맷 검사 · 로딩 (원본 / 정제)
    validate  코드 · 범위 · 단위 · 결측 · 이상치 검증 보고서
    analysis  기술통계 · 타입 구분 · 질환군 비교
    db        DuckDB SQL 조회
    plots     그래프
    sample    테스트·데모용 합성 데이터
"""
__version__ = "1.0.0"
