# 📈 T-분포 기반 주가 시뮬레이션 (Monte Carlo)

이 프로젝트는 과거 주가 데이터를 분석하여 T-분포(Student's t-distribution)를 기반으로 미래 주가를 시뮬레이션하는 Streamlit 애플리케이션입니다.

## 주요 기능
- **실시간 데이터**: `yfinance`를 통해 최신 주가 데이터 수집
- **기초 통계 분석**: 평균, 변동성, 왜도, 첨도 및 T-분포 파라미터(df) 산출
- **몬테카를로 시뮬레이션**: T-분포 기반의 확률적 미래 가격 경로 생성
- **신뢰구간 시각화**: 95% 신뢰구간 음영 및 평균 시나리오 표시
- **리스크 분석**: 목표 수익률 달성 확률 계산기 및 VaR(Value at Risk) 지표 제공

## 설치 및 실행 방법

1. 저장소를 클론합니다.
2. 필요한 패키지를 설치합니다:
   ```bash
   pip install -r requirements.txt
   ```
3. 애플리케이션을 실행합니다:
   ```bash
   streamlit run app.py
   ```

## 배포
이 앱은 [Streamlit Community Cloud](https://streamlit.io/cloud)에 최적화되어 있습니다.
