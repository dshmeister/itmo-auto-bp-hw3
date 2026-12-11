"""
IT Support Automation Dashboard — Streamlit
Запуск: streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import random

# ============================================================
# CONFIG
# ============================================================
st.set_page_config(
    page_title="IT Support Automation Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# SAMPLE DATA GENERATION (replace with real DB queries)
# ============================================================
@st.cache_data(ttl=300)
def generate_sample_data(days=14):
    """Генерация реалистичных тестовых данных для демо."""
    np.random.seed(42)
    random.seed(42)
    
    end_date = datetime.now().replace(hour=23, minute=59, second=59, microsecond=0)
    start_date = end_date - timedelta(days=days)
    
    # Business hours: 9-18, Mon-Fri
    def is_business_hour(dt):
        return dt.weekday() < 5 and 9 <= dt.hour < 18
    
    n_tickets = 2000
    categories = ['standard', 'critical', 'rights_change']
    cat_weights = [0.75, 0.15, 0.10]
    channels = ['email', 'web_form']
    priorities = ['P1', 'P2', 'P3']
    queues = ['incident_management', 'access_management', 'second_line_support', 'first_line']
    statuses = ['resolved', 'closed_no_confirmation', 'insufficient_data', 'open', 'escalated']
    
    data = []
    for i in range(n_tickets):
        created = start_date + timedelta(
            seconds=random.randint(0, int((end_date - start_date).total_seconds()))
        )
        
        cat = random.choices(categories, weights=cat_weights)[0]
        channel = random.choice(channels)
        priority = random.choices(priorities, weights=[0.1, 0.3, 0.6])[0]
        
        # Time to first response (business hours)
        if cat == 'critical':
            ttfh_hours = np.random.exponential(0.5)
        elif cat == 'rights_change':
            ttfh_hours = np.random.exponential(2)
        else:
            ttfh_hours = np.random.exponential(1.5)
        
        # Time to resolve
        if cat == 'critical':
            ttr_hours = ttfh_hours + np.random.exponential(2)
        elif cat == 'rights_change':
            ttr_hours = ttfh_hours + np.random.exponential(8)
        else:
            ttr_hours = ttfh_hours + np.random.exponential(3)
        
        # Automation flags
        auto_classified = random.random() < 0.92
        auto_resolved = (cat == 'standard') and (random.random() < 0.45)
        draft_generated = (cat == 'standard') and (random.random() < 0.8)
        draft_accepted = draft_generated and (random.random() < 0.85)
        
        # FCR
        fcr = auto_resolved or (draft_generated and draft_accepted and random.random() < 0.7)
        
        # Escalation
        escalated = (cat != 'standard') or (not auto_resolved and random.random() < 0.15)
        
        # Resolution status
        if auto_resolved:
            status = 'resolved'
        elif random.random() < 0.12:
            status = 'closed_no_confirmation'
        elif random.random() < 0.05:
            status = 'insufficient_data'
        else:
            status = 'resolved'
        
        first_response = created + timedelta(hours=ttfh_hours)
        resolved = created + timedelta(hours=ttr_hours)
        
        failure_stage = random.choices(['', 'T04 Поиск статьи', 'T06 Эскалация'], weights=[96, 3, 1])[0]
        recovered = bool(failure_stage) and random.random() < 0.8
        data.append({
            'failure_stage': failure_stage,
            'failure_at': first_response if failure_stage else pd.NaT,
            'failure_reason': {'': '', 'T04 Поиск статьи': 'Тайм-аут поиска в базе знаний',
                               'T06 Эскалация': 'Очередь назначения недоступна'}[failure_stage],
            'recovered': recovered,
            'ticket_id': f'TKT-{10000+i}',
            'created_at': created,
            'first_response_at': first_response,
            'resolved_at': resolved,
            'category': cat,
            'channel': channel,
            'priority': priority,
            'queue': random.choice(queues),
            'status': status,
            'ttfr_hours': round(ttfh_hours, 2),
            'ttr_hours': round(ttr_hours, 2),
            'auto_classified': auto_classified,
            'auto_resolved': auto_resolved,
            'draft_generated': draft_generated,
            'draft_accepted': draft_accepted,
            'fcr': (fcr and not escalated) if status == 'resolved' else np.nan,
            'escalated': escalated,
            'predicted_category': cat if auto_classified else random.choice([c for c in categories if c != cat]),
            'kb_hit': random.random() < 0.87 if draft_generated else np.nan,
            'assignee': f'agent_{random.randint(1, 8)}'
        })
    
    df = pd.DataFrame(data)
    df['fcr'] = df['fcr'].astype(float)
    df['date'] = df['created_at'].dt.date
    df['hour'] = df['created_at'].dt.hour
    df['weekday'] = df['created_at'].dt.day_name()
    df['week'] = df['created_at'].dt.isocalendar().week
    
    return df

df = generate_sample_data(14)

# ============================================================
# SIDEBAR FILTERS
# ============================================================
st.sidebar.header("🔍 Фильтры")

date_range = st.sidebar.date_input(
    "Период",
    value=(df['date'].min(), df['date'].max()),
    min_value=df['date'].min(),
    max_value=df['date'].max()
)

if len(date_range) == 2:
    start_d, end_d = date_range
    mask = (df['date'] >= start_d) & (df['date'] <= end_d)
    df_filtered = df[mask].copy()
else:
    df_filtered = df.copy()

categories_sel = st.sidebar.multiselect(
    "Категория", df['category'].unique(), default=df['category'].unique()
)
df_filtered = df_filtered[df_filtered['category'].isin(categories_sel)]

channels_sel = st.sidebar.multiselect(
    "Канал", df['channel'].unique(), default=df['channel'].unique()
)
df_filtered = df_filtered[df_filtered['channel'].isin(channels_sel)]

priorities_sel = st.sidebar.multiselect(
    "Приоритет", df['priority'].unique(), default=df['priority'].unique()
)
df_filtered = df_filtered[df_filtered['priority'].isin(priorities_sel)]

# ============================================================
# HEADER
# ============================================================
st.title("📊 IT Support Automation Dashboard")
st.caption("Учебная модель на синтетических заявках. Калибровочные показатели ИИ, причины нарушений и просрочки показаны на примерах.")
if df_filtered.empty:
    st.info("По выбранным фильтрам заявок нет. Измените период или набор категорий.")
    st.stop()
st.caption(f"Обновлено: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Заявок в выборке: {len(df_filtered):,}")

# ============================================================
# KPI ROW
# ============================================================
col1, col2, col3, col4, col5, col6 = st.columns(6)

st.sidebar.download_button("Скачать выбранные заявки (CSV)", df_filtered.to_csv(index=False).encode("utf-8-sig"), "tickets.csv", "text/csv")
mttr = df_filtered['ttr_hours'].mean()
ttfr = df_filtered['ttfr_hours'].mean()
fcr_rate = df_filtered['fcr'].mean() * 100
sla_compliance = (df_filtered['ttr_hours'] <= 4).mean() * 100  # SLA = 4 часа
auto_cov = df_filtered['auto_resolved'].mean() * 100
volume = len(df_filtered)

with col1:
    st.metric("📥 Заявки за период", f"{volume:,}", delta=f"{(volume/((date_range[-1]-date_range[0]).days+1 if len(date_range)==2 else df['date'].nunique())):.0f}/день")
with col2:
    st.metric("⏱ MTTR", f"{mttr:.1f} ч", delta=f"{(mttr-4):+.1f} ч vs SLA", delta_color="inverse")
with col3:
    st.metric("⚡ TTFR", f"{ttfr:.1f} ч", delta=f"{(ttfr-0.5):+.1f} ч vs target", delta_color="inverse")
with col4:
    st.metric("✅ FCR", f"{fcr_rate:.1f}%", delta=f"{(fcr_rate-75):+.1f}% vs target", delta_color="normal")
with col5:
    st.metric("📋 SLA Compliance", f"{sla_compliance:.1f}%", delta=f"{(sla_compliance-95):+.1f}% vs target", delta_color="normal")
with col6:
    st.metric("🤖 Automation Coverage", f"{auto_cov:.1f}%", delta=f"{(auto_cov-40):+.1f}% vs target", delta_color="normal")

# ============================================================
# TABS
# ============================================================
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📈 Overview", "📊 Volume & Flow", "⏱ Time Metrics", 
    "✅ Quality", "🤖 Automation", "📋 SLA", "👥 Agents"
])

# ----------------------------------------------------------
# TAB 1: OVERVIEW
# ----------------------------------------------------------
with tab1:
    st.subheader("Тренды KPI за выбранный период")
    
    daily = df_filtered.groupby('date').agg(
        volume=('ticket_id', 'count'),
        mttr=('ttr_hours', 'mean'),
        ttfr=('ttfr_hours', 'mean'),
        fcr=('fcr', 'mean'),
        sla=('ttr_hours', lambda x: (x <= 4).mean()),
        auto_cov=('auto_resolved', 'mean')
    ).reset_index()
    
    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=('Volume', 'MTTR (ч)', 'TTFR (ч)', 'FCR (%)', 'SLA Compliance (%)', 'Automation Coverage (%)'),
        vertical_spacing=0.08
    )
    
    fig.add_trace(go.Scatter(x=daily['date'], y=daily['volume'], mode='lines+markers', name='Volume'), row=1, col=1)
    fig.add_trace(go.Scatter(x=daily['date'], y=daily['mttr'], mode='lines+markers', name='MTTR'), row=1, col=2)
    fig.add_trace(go.Scatter(x=daily['date'], y=daily['ttfr'], mode='lines+markers', name='TTFR'), row=2, col=1)
    fig.add_trace(go.Scatter(x=daily['date'], y=daily['fcr']*100, mode='lines+markers', name='FCR'), row=2, col=2)
    fig.add_trace(go.Scatter(x=daily['date'], y=daily['sla']*100, mode='lines+markers', name='SLA'), row=3, col=1)
    fig.add_trace(go.Scatter(x=daily['date'], y=daily['auto_cov']*100, mode='lines+markers', name='Auto Cov'), row=3, col=2)
    
    # SLA target lines
    fig.add_hline(y=4, line_dash="dash", line_color="red", row=1, col=2, annotation_text="SLA=4ч")
    fig.add_hline(y=0.5, line_dash="dash", line_color="orange", row=2, col=1, annotation_text="Цель=30 мин")
    fig.add_hline(y=75, line_dash="dash", line_color="green", row=2, col=2, annotation_text="Target=75%")
    fig.add_hline(y=95, line_dash="dash", line_color="green", row=3, col=1, annotation_text="Target=95%")
    fig.add_hline(y=40, line_dash="dash", line_color="blue", row=3, col=2, annotation_text="Target=40%")
    
    fig.update_layout(height=700, showlegend=False, template="plotly_white")
    st.plotly_chart(fig, use_container_width=True)
    
    # Category breakdown
    col1, col2 = st.columns(2)
    with col1:
        cat_dist = df_filtered['category'].value_counts().reset_index()
        cat_dist.columns = ['category', 'count']
        fig = px.pie(cat_dist, values='count', names='category', title='Распределение по категориям', hole=0.4)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        channel_dist = df_filtered['channel'].value_counts().reset_index()
        channel_dist.columns = ['channel', 'count']
        fig = px.pie(channel_dist, values='count', names='channel', title='Распределение по каналам', hole=0.4)
        st.plotly_chart(fig, use_container_width=True)

# ----------------------------------------------------------
# TAB 2: VOLUME & FLOW
# ----------------------------------------------------------
with tab2:
    st.subheader("Входящий / Исходящий поток")
    
    # Показываем движение когорты заявок, попавших в фильтр по дате создания.
    incoming = df_filtered.groupby('date').size()
    departures = df_filtered.groupby(df_filtered['resolved_at'].dt.date).size()
    daily_flow = pd.concat([incoming.rename('incoming'), departures.rename('resolved')], axis=1).fillna(0).sort_index()
    daily_flow['backlog'] = (daily_flow['incoming'] - daily_flow['resolved']).cumsum()
    daily_flow = daily_flow.rename_axis('date').reset_index()
    st.caption("Когорта по дате регистрации. Выбытие учитывается в день завершения обработки при любом исходе.")

    fig = go.Figure()
    fig.add_trace(go.Bar(x=daily_flow['date'], y=daily_flow['incoming'], name='Incoming', marker_color='#3498db'))
    fig.add_trace(go.Bar(x=daily_flow['date'], y=daily_flow['resolved'], name='Resolved', marker_color='#2ecc71'))
    fig.add_trace(go.Scatter(x=daily_flow['date'], y=daily_flow['backlog'], name='Backlog', mode='lines+markers', line=dict(color='#e74c3c', width=3), yaxis='y2'))
    
    fig.update_layout(
        title='Daily Flow & Backlog',
        yaxis=dict(title='Tickets'),
        yaxis2=dict(title='Backlog', overlaying='y', side='right'),
        barmode='group',
        template='plotly_white',
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)
    
    col1, col2 = st.columns(2)
    with col1:
        # By weekday
        weekday_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        wd = df_filtered.groupby('weekday').size().reindex(weekday_order).reset_index()
        wd.columns = ['weekday', 'count']
        fig = px.bar(wd, x='weekday', y='count', title='Volume по дням недели', color='count', color_continuous_scale='Blues')
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # By hour
        hr = df_filtered.groupby('hour').size().reset_index()
        hr.columns = ['hour', 'count']
        fig = px.bar(hr, x='hour', y='count', title='Volume по часам', color='count', color_continuous_scale='Viridis')
        st.plotly_chart(fig, use_container_width=True)
    
    # Queue distribution
    queue_dist = df_filtered['queue'].value_counts().reset_index()
    queue_dist.columns = ['queue', 'count']
    fig = px.bar(queue_dist, x='queue', y='count', title='Распределение по очередям', color='count')
    st.plotly_chart(fig, use_container_width=True)

# ----------------------------------------------------------
# TAB 3: TIME METRICS
# ----------------------------------------------------------
with tab3:
    st.subheader("Временные метрики (календарные часы)")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # MTTR distribution
        fig = px.histogram(df_filtered, x='ttr_hours', nbins=30, title='Распределение MTTR (ч)', marginal='box')
        fig.add_vline(x=4, line_dash="dash", line_color="red", annotation_text="SLA=4ч")
        fig.add_vline(x=df_filtered['ttr_hours'].median(), line_dash="dot", line_color="blue", annotation_text=f"Median={df_filtered['ttr_hours'].median():.1f}")
        st.plotly_chart(fig, use_container_width=True)
        
        # TTFR distribution
        fig = px.histogram(df_filtered, x='ttfr_hours', nbins=30, title='Распределение TTFR (ч)', marginal='box')
        fig.add_vline(x=0.5, line_dash="dash", line_color="orange", annotation_text="Цель=30 мин")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # MTTR by category
        fig = px.box(df_filtered, x='category', y='ttr_hours', color='category', title='MTTR по категориям')
        fig.add_hline(y=4, line_dash="dash", line_color="red", annotation_text="SLA=4ч")
        st.plotly_chart(fig, use_container_width=True)
        
        # MTTR by priority
        fig = px.box(df_filtered, x='priority', y='ttr_hours', color='priority', title='MTTR по приоритетам', category_orders={'priority': ['P1', 'P2', 'P3']})
        st.plotly_chart(fig, use_container_width=True)
    
    # Percentiles table
    st.subheader("Процентили (календарные часы)")
    pctls = df_filtered.groupby('category')['ttr_hours'].quantile([0.5, 0.75, 0.9, 0.95, 0.99]).unstack()
    pctls.columns = [f'P{int(c*100)}' for c in pctls.columns]
    pctls = pctls.round(1)
    st.dataframe(pctls, use_container_width=True)

# ----------------------------------------------------------
# TAB 4: QUALITY
# ----------------------------------------------------------
with tab4:
    st.subheader("Метрики качества процесса")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        fcr_by_cat = df_filtered.groupby('category')['fcr'].mean().reset_index()
        fcr_by_cat['fcr'] = fcr_by_cat['fcr'] * 100
        fig = px.bar(fcr_by_cat, x='category', y='fcr', title='FCR по категориям (%)', color='category')
        fig.add_hline(y=75, line_dash="dash", line_color="green", annotation_text="Target=75%")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        esc_rate = df_filtered.groupby('category')['escalated'].mean().reset_index()
        esc_rate['escalated'] = esc_rate['escalated'] * 100
        fig = px.bar(esc_rate, x='category', y='escalated', title='Escalation Rate по категориям (%)', color='category')
        st.plotly_chart(fig, use_container_width=True)
    
    with col3:
        # Resolution outcomes
        outcome = df_filtered['status'].value_counts().reset_index()
        outcome.columns = ['status', 'count']
        fig = px.pie(outcome, values='count', names='status', title='Исходы закрытия', hole=0.4)
        st.plotly_chart(fig, use_container_width=True)
    
    # Reassign rate (simulated)
    st.subheader("Циклы уточнения и переназначения")
    # Simulated data for demo
    clar_data = pd.DataFrame({
        'category': ['standard', 'critical', 'rights_change'],
        'avg_clarifications': [0.8, 0.2, 1.5],
        'reassign_rate': [0.08, 0.02, 0.12]
    })
    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(clar_data, x='category', y='avg_clarifications', title='Среднее число циклов уточнения', color='category')
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.bar(clar_data, x='category', y='reassign_rate', title='Reassign Rate по категориям', color='category')
        st.plotly_chart(fig, use_container_width=True)

# ----------------------------------------------------------
# TAB 5: AUTOMATION
# ----------------------------------------------------------
with tab5:
    st.subheader("Метрики автоматизации (AI-агент)")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        class_acc = df_filtered['auto_classified'].mean()
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=class_acc*100,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "Classification Accuracy"},
            delta={'reference': 92},
            gauge={'axis': {'range': [0, 100]}, 'bar': {'color': "darkblue"},
                   'steps': [{'range': [0, 85], 'color': "lightgray"}, {'range': [85, 95], 'color': "yellow"}],
                   'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 92}}
        ))
        fig.update_layout(height=250)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        critical_recall = df_filtered.loc[df_filtered['category'] == 'critical', 'auto_classified'].mean()
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=critical_recall*100,
            title={'text': "Critical Detection Recall"},
            delta={'reference': 95},
            gauge={'axis': {'range': [0, 100]}, 'bar': {'color': "red"},
                   'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 95}}
        ))
        fig.update_layout(height=250)
        st.plotly_chart(fig, use_container_width=True)
    
    with col3:
        draft_accept = df_filtered[df_filtered['draft_generated']]['draft_accepted'].mean()
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=draft_accept*100,
            title={'text': "Draft Acceptance Rate"},
            delta={'reference': 70},
            gauge={'axis': {'range': [0, 100]}, 'bar': {'color': "green"},
                   'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 70}}
        ))
        fig.update_layout(height=250)
        st.plotly_chart(fig, use_container_width=True)
    
    with col4:
        kb_recall = df_filtered['kb_hit'].mean()
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=kb_recall*100,
            title={'text': "KB Search Recall@3"},
            delta={'reference': 85},
            gauge={'axis': {'range': [0, 100]}, 'bar': {'color': "purple"},
                   'threshold': {'line': {'color': "red", 'width': 4}, 'thickness': 0.75, 'value': 85}}
        ))
        fig.update_layout(height=250)
        st.plotly_chart(fig, use_container_width=True)
    
    st.subheader("Сбои агента")
    st.caption("Учебный журнал. Единица учёта — заявка с ошибкой на первой попытке.")
    failed = df_filtered[df_filtered['failure_stage'] != '']
    pending = failed[~failed['recovered']]
    left, middle, right = st.columns(3)
    left.metric("Сбой на первой попытке", len(failed))
    middle.metric("Доля заявок со сбоем", f"{100 * len(failed) / len(df_filtered):.1f}%")
    right.metric("Требуют разбора", len(pending))
    if not failed.empty:
        st.write("Повторяющиеся ошибки за выбранный период")
        counts = failed.groupby(['failure_stage', 'failure_reason']).size().rename('Число заявок').reset_index()
        st.dataframe(counts, hide_index=True)
    st.write("Заявки для ручного разбора")
    st.dataframe(pending[['ticket_id', 'failure_at', 'failure_stage', 'failure_reason', 'queue']], hide_index=True)
    if not pending.empty:
        case = pending.sort_values('failure_at').iloc[-1]
        st.info(f"Пример из журнала: {case.ticket_id}, {case.failure_at:%d.%m %H:%M}. "
                f"Этап: {case.failure_stage}. Причина: {case.failure_reason}. "
                f"Повтор не восстановил обработку. Ответственная очередь: {case.queue}. "
                "Оператор проверяет доступность сервиса и историю карточки перед повторной отправкой.")
    st.caption("После неудачного повтора оператор проверяет карточку и передаёт её в ручную очередь.")

    # Automation coverage trend
    st.subheader("Automation Coverage Trend")
    daily_auto = df_filtered.groupby('date').agg(
        total=('ticket_id', 'count'),
        auto=('auto_resolved', 'sum')
    ).reset_index()
    daily_auto['coverage'] = daily_auto['auto'] / daily_auto['total'] * 100
    
    fig = px.line(daily_auto, x='date', y='coverage', markers=True, title='Automation Coverage по дням (%)')
    fig.add_hline(y=40, line_dash="dash", line_color="blue", annotation_text="Target=40%")
    fig.update_layout(template='plotly_white', height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    # Classification confusion matrix (simulated)
    st.subheader("Classification Quality (Simulated)")
    conf_data = pd.crosstab(df_filtered['category'], df_filtered['predicted_category'], normalize='index')
    fig = px.imshow(conf_data,
                    text_auto='.2f', aspect='auto', 
                    title='Confusion Matrix (Normalized)',
                    color_continuous_scale='Blues')
    st.plotly_chart(fig, use_container_width=True)

# ----------------------------------------------------------
# TAB 6: SLA
# ----------------------------------------------------------
with tab6:
    st.subheader("SLA Compliance Analysis")
    
    # SLA by priority
    sla_by_priority = df_filtered.groupby('priority').apply(
        lambda x: pd.Series({
            'total': len(x),
            'within_sla': (x['ttr_hours'] <= 4).sum(),
            'sla_rate': (x['ttr_hours'] <= 4).mean() * 100
        })
    ).reset_index()
    
    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(sla_by_priority, x='priority', y='sla_rate', color='priority',
                     title='SLA Compliance по приоритетам (%)', category_orders={'priority': ['P1', 'P2', 'P3']})
        fig.add_hline(y=95, line_dash="dash", line_color="green", annotation_text="Target=95%")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        fig = px.bar(sla_by_priority, x='priority', y=['within_sla', 'total'], 
                     title='Tickets within SLA vs Total', barmode='group')
        st.plotly_chart(fig, use_container_width=True)
    
    # SLA by category
    sla_by_cat = df_filtered.groupby('category').apply(
        lambda x: pd.Series({
            'total': len(x),
            'within_sla': (x['ttr_hours'] <= 4).sum(),
            'sla_rate': (x['ttr_hours'] <= 4).mean() * 100
        })
    ).reset_index()
    
    fig = px.bar(sla_by_cat, x='category', y='sla_rate', color='category',
                 title='SLA Compliance по категориям (%)')
    fig.add_hline(y=95, line_dash="dash", line_color="green", annotation_text="Target=95%")
    st.plotly_chart(fig, use_container_width=True)
    
    # Overdue tickets
    st.subheader("Overdue Tickets (Open & Past Due)")
    # Simulated overdue data
    overdue_data = pd.DataFrame({
        'date': pd.date_range(end=datetime.now(), periods=14, freq='D'),
        'overdue_count': np.random.poisson(3, 14),
        'overdue_rate': np.random.uniform(0.02, 0.08, 14)
    })
    fig = px.line(overdue_data, x='date', y='overdue_count', markers=True, title='Overdue Tickets Count (14 days)')
    fig.add_hline(y=5, line_dash="dash", line_color="red", annotation_text="Alert threshold=5")
    st.plotly_chart(fig, use_container_width=True)
    
    # Breach reasons
    breach_reasons = pd.DataFrame({
        'reason': ['Waiting for specialist', 'Missing info from student', 'KB article not found', 'High volume', 'System issue'],
        'count': [45, 32, 18, 12, 5]
    })
    fig = px.pie(breach_reasons, values='count', names='reason', title='SLA Breach Root Causes', hole=0.4)
    st.plotly_chart(fig, use_container_width=True)

# ----------------------------------------------------------
# TAB 7: AGENTS
# ----------------------------------------------------------
with tab7:
    st.subheader("Agent Performance")
    
    agent_stats = df_filtered.groupby('assignee').agg(
        tickets=('ticket_id', 'count'),
        mttr=('ttr_hours', 'mean'),
        fcr=('fcr', 'mean'),
        auto_rate=('auto_resolved', 'mean')
    ).reset_index()
    agent_stats['mttr'] = agent_stats['mttr'].round(1)
    agent_stats['fcr'] = (agent_stats['fcr'] * 100).round(1)
    agent_stats['auto_rate'] = (agent_stats['auto_rate'] * 100).round(1)
    
    st.dataframe(agent_stats, use_container_width=True, hide_index=True)
    
    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(agent_stats, x='assignee', y='tickets', title='Tickets per Agent', color='tickets')
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        fig = px.scatter(agent_stats, x='mttr', y='fcr', size='tickets', color='assignee',
                         title='MTTR vs FCR per Agent', hover_data=['assignee'])
        fig.add_vline(x=4, line_dash="dash", line_color="red", annotation_text="SLA=4ч")
        fig.add_hline(y=75, line_dash="dash", line_color="green", annotation_text="FCR Target=75%")
        st.plotly_chart(fig, use_container_width=True)
    
    # Queue load heatmap (simulated)
    st.subheader("Queue Load Heatmap (Week x Queue)")
    queues = df_filtered['queue'].unique()
    days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    heat_data = pd.crosstab(df_filtered['created_at'].dt.dayofweek, df_filtered['queue']).reindex(index=range(7), columns=queues, fill_value=0).to_numpy()
    fig = px.imshow(heat_data, x=queues, y=days, aspect='auto',
                    title='Ticket Volume by Weekday & Queue',
                    color_continuous_scale='Blues', text_auto=True)
    st.plotly_chart(fig, use_container_width=True)

# ============================================================
# FOOTER
# ============================================================
st.markdown("---")
st.caption(
    "📊 IT Support Automation Dashboard | "
    "Data: Sample (replace with real DB) | "
    "Built with Streamlit + Plotly | "
    "Auto BP HW3"
)