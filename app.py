import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from scipy.stats import t
import datetime

# 페이지 설정
st.set_page_config(page_title="T-분포 기반 주가 시뮬레이션", layout="wide")

st.title("📈 T-분포 기반 몬테카를로 주가 시뮬레이션")
st.markdown("""
이 애플리케이션은 과거 주가 데이터를 바탕으로 수익률의 **T-분포(Student's t-distribution)**를 추정하고, 
이를 이용해 미래 주가를 시뮬레이션합니다. T-분포는 정규분포보다 '두꺼운 꼬리(Fat-tail)'를 가져 극단적인 변동성을 더 잘 반영합니다.
""")

# 세션 상태 초기화
if 'simulation_df' not in st.session_state:
    st.session_state['simulation_df'] = None
if 'last_price' not in st.session_state:
    st.session_state['last_price'] = None
if 'close_prices' not in st.session_state:
    st.session_state['close_prices'] = None
if 'prediction_days' not in st.session_state:
    st.session_state['prediction_days'] = None
if 'calc_results' not in st.session_state:
    st.session_state['calc_results'] = None
if 'target_return' not in st.session_state:
    st.session_state['target_return'] = 10.0

# 사이드바 설정
st.sidebar.header("설정")
ticker = st.sidebar.text_input("주식 티커 (예: AAPL, TSLA, ^GSPC)", value="AAPL")
start_date = st.sidebar.date_input("과거 데이터 시작일", datetime.date(2023, 1, 1))
end_date = st.sidebar.date_input("과거 데이터 종료일", datetime.date.today())

prediction_days = st.sidebar.slider("예측 기간 (일)", min_value=10, max_value=252, value=60)
num_simulations = st.sidebar.slider("시뮬레이션 횟수", min_value=10, max_value=1000, value=100)
run_simulation = st.sidebar.button("시뮬레이션 실행")

@st.cache_data
def load_data(ticker, start, end):
    data = yf.download(ticker, start=start, end=end)
    return data

try:
    data = load_data(ticker, start_date, end_date)

    if data.empty:
        st.error("데이터를 불러올 수 없습니다. 티커나 날짜를 확인해주세요.")
    else:
        # 데이터 전처리
        close_prices = data['Close']
        log_returns = np.log(close_prices / close_prices.shift(1)).dropna()
        returns = close_prices.pct_change().dropna()

        # 분석 요약 데이터 준비
        mean_ret = log_returns.mean().values[0] if isinstance(log_returns.mean(), pd.Series) else log_returns.mean()
        std_ret = log_returns.std().values[0] if isinstance(log_returns.std(), pd.Series) else log_returns.std()
        skew_ret = log_returns.skew().values[0] if isinstance(log_returns.skew(), pd.Series) else log_returns.skew()
        kurt_ret = log_returns.kurtosis().values[0] if isinstance(log_returns.kurtosis(), pd.Series) else log_returns.kurtosis()
        df_fit, loc_fit, scale_fit = t.fit(returns)

        st.subheader(f"📊 {ticker} 분석 요약")
        m1, m2, m3, m4, m5, m6 = st.columns(6)
        
        # 현재가 추출
        current_p = float(close_prices.iloc[-1].values[0] if isinstance(close_prices.iloc[-1], pd.Series) else close_prices.iloc[-1])
        
        m1.metric("현재가", f"{current_p:.2f}")
        m2.metric("평균 수익률", f"{mean_ret:.3%}")
        m3.metric("변동성", f"{std_ret:.3%}")
        m4.metric("왜도", f"{skew_ret:.2f}")
        m5.metric("첨도", f"{kurt_ret:.2f}")
        m6.metric("자유도(df)", f"{df_fit:.1f}")

        # 시나리오 데이터를 위한 변수
        last_price = current_p

        # 시뮬레이션 버튼 클릭 시 데이터 업데이트
        if run_simulation:
            with st.spinner('시뮬레이션 실행 중...'):
                simulation_df = pd.DataFrame()
                for i in range(num_simulations):
                    random_returns = t.rvs(df_fit, loc=loc_fit, scale=scale_fit, size=prediction_days)
                    price_path = [last_price]
                    for r in random_returns:
                        price_path.append(price_path[-1] * (1 + r))
                    simulation_df[f"Sim {i+1}"] = price_path
                
                # 세션 상태 저장
                st.session_state['simulation_df'] = simulation_df
                st.session_state['last_price'] = last_price
                st.session_state['close_prices'] = close_prices
                st.session_state['prediction_days'] = prediction_days
                st.session_state['calc_results'] = None

        # 결과 표시 영역
        if st.session_state['simulation_df'] is not None:
            sim_df = st.session_state['simulation_df']
            lp = st.session_state['last_price']
            cp = st.session_state['close_prices']
            p_days = st.session_state['prediction_days']

            tab1, tab2, tab3 = st.tabs(["🚀 시뮬레이션 경로", "🎯 최종 가격 분포", "⚖️ 수익률 및 리스크"])

            with tab1:
                st.markdown("### 🚀 미래 주가 경로 시뮬레이션")
                fig = go.Figure()
                historical_display = cp.tail(100)
                fig.add_trace(go.Scatter(x=historical_display.index, y=historical_display.values.flatten(), name="과거 주가", line=dict(color="black", width=2)))

                last_date = cp.index[-1]
                sim_dates = [last_date + datetime.timedelta(days=i) for i in range(p_days + 1)]
                mean_path = sim_df.mean(axis=1)
                upper_bound = sim_df.quantile(0.95, axis=1)
                lower_bound = sim_df.quantile(0.05, axis=1)

                for i in range(min(len(sim_df.columns), 50)):
                    fig.add_trace(go.Scatter(x=sim_dates, y=sim_df.iloc[:, i], mode='lines', line=dict(width=1), opacity=0.15, showlegend=False))

                fig.add_trace(go.Scatter(x=sim_dates + sim_dates[::-1], y=pd.concat([upper_bound, lower_bound[::-1]]).values.flatten(), fill='toself', fillcolor='rgba(255, 0, 0, 0.1)', line=dict(color='rgba(255, 255, 255, 0)'), name="95% 신뢰구간"))
                fig.add_trace(go.Scatter(x=sim_dates, y=mean_path, name="평균 시나리오", line=dict(color="red", width=3)))
                fig.update_layout(xaxis_title="날짜", yaxis_title="주가", template="plotly_white", hovermode="x unified")
                st.plotly_chart(fig, use_container_width=True)

            with tab2:
                st.markdown("### 🎯 최종 시점 가격 분포 분석")
                final_prices = sim_df.iloc[-1]
                c1, c2, c3 = st.columns(3)
                c1.metric("최종 평균 예상가", f"{final_prices.mean():.2f}")
                c2.metric("최종 상위 5% (낙관)", f"{final_prices.quantile(0.95):.2f}")
                c3.metric("최종 하위 5% (비관)", f"{final_prices.quantile(0.05):.2f}")

                fig_hist = go.Figure(data=[go.Histogram(x=final_prices, nbinsx=30, marker_color='skyblue', opacity=0.7)])
                fig_hist.update_layout(title=f"{p_days}일 후 예상 주가 히스토그램", xaxis_title="최종 주가", yaxis_title="빈도", template="plotly_white")
                st.plotly_chart(fig_hist, use_container_width=True)

            with tab3:
                st.markdown("### ⚖️ 수익률 달성 확률 및 리스크 지표")
                final_prices = sim_df.iloc[-1]
                col_calc1, col_calc2 = st.columns([1, 2])
                
                with col_calc1:
                    st.write("**목표 수익률 계산기**")
                    with st.form("probability_form", clear_on_submit=False):
                        target_ret = st.number_input("목표 수익률 설정 (%)", 
                                                   value=st.session_state['target_return'], 
                                                   step=1.0)
                        submit = st.form_submit_button("확률 계산하기")
                        
                        if submit:
                            st.session_state['target_return'] = target_ret
                            t_price = lp * (1 + target_ret / 100)
                            p_success = (final_prices >= t_price).mean()
                            p_loss = (final_prices < lp).mean()
                            
                            st.session_state['calc_results'] = {
                                'target_price': t_price,
                                'prob_success': p_success,
                                'prob_loss': p_loss,
                                'target_pct': target_ret
                            }
                    
                    if st.session_state['calc_results'] is not None:
                        res = st.session_state['calc_results']
                        st.write(f"목표 주가: **{res['target_price']:.2f}**")
                        st.metric("목표 도달 확률", f"{res['prob_success']:.1%}")
                        st.info(f"수익률 목표: {res['target_pct']:.1f}%")
                    else:
                        st.info("목표 수익률 입력 후 '확률 계산하기'를 눌러주세요.")
                
                with col_calc2:
                    st.write("**주요 리스크 지표**")
                    var_95 = lp - final_prices.quantile(0.05)
                    var_99 = lp - final_prices.quantile(0.01)
                    risk_data = {
                        "지표": ["95% VaR (금액)", "99% VaR (금액)", "최대 예상 손실률", "기대 수익률 (평균)"],
                        "값": [f"{max(0, var_95):.2f}", f"{max(0, var_99):.2f}", f"{((final_prices.min() - lp) / lp):.1%}", f"{((final_prices.mean() - lp) / lp):.1%}"],
                        "설명": ["5% 확률로 발생할 수 있는 최소 손실액", "1% 확률로 발생할 수 있는 최소 손실액", "시뮬레이션 중 가장 최악의 결과", "전체 시나리오의 평균 수익률"]
                    }
                    st.table(pd.DataFrame(risk_data))
                    
                    if st.session_state['calc_results'] is not None:
                        res = st.session_state['calc_results']
                        st.metric("원금 손실 확률 (현재가 미달)", f"{res['prob_loss']:.1%}")

        else:
            st.warning("왼쪽 사이드바의 '시뮬레이션 실행' 버튼을 눌러주세요.")

except Exception as e:
    st.error(f"오류가 발생했습니다: {e}")
    st.info("티커를 올바르게 입력했는지 확인해 주세요 (예: AAPL, ^KS11 등).")
