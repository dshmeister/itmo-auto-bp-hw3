# Описание бизнес-метрик для автоматизированной IT-поддержки учебного центра

**Проект:** Автоматизация обработки обращений студентов (Auto BP HW2 → HW3)  
**Автор:** Кирилл Волосников  
**Процесс:** Обработка заявок студентов в ИТ-поддержку учебного портала  
**Дата:** 2026-12-11  
**Версия:** 1.0

---

## 1. Цели измерения (связь с целями бизнеса)

| Бизнес-цель | Метрика | Целевое значение |
|-------------|---------|------------------|
| Сократить время от регистрации до решения | **MTTR (Mean Time To Resolve)** | ≤ 4 часа (гипотеза AS-IS: около 12 часов) |
| Повысить качество первого ответа | **FCR (First Contact Resolution)** | ≥ 75% |
| Обеспечить соблюдение SLA | **SLA Compliance Rate** | ≥ 95% |
| Снизить нагрузку на операторов | **Agent Utilization / Tickets per Agent** | ≤ 30 заявок/день на оператора |
| Повысить удовлетворённость студентов | **CSAT (Customer Satisfaction)** | ≥ 4.2 / 5.0 |
| Контроль качества автоматизации | **Automation Accuracy Rate** | ≥ 90% |

---

## 2. Операционные метрики (реальное время / ежедневно)

### 2.1. Временные метрики

| Метрика | Формула | Источник данных | Частота | Порог тревоги |
|---------|---------|-----------------|---------|---------------|
| **Time to First Response (TTFR)** | `mean(first_response_at - created_at)` | ticket_system | ежедневно | > 30 мин |
| **Time to Resolution (TTR)** | `mean(resolved_at - created_at)` | ticket_system | ежедневно | > 4 часа |
| **Time to Close** | `mean(closed_at - created_at)` | ticket_system | ежедневно | > 6 часов |
| **Time in Queue** | `mean(assigned_at - created_at)` | ticket_system | ежедневно | > 15 мин |
| **Overdue Tickets Rate** | `count(status != closed AND due_at < now) / total_open` | ticket_system | ежечасно | > 5% |

### 2.2. Объёмные метрики

| Метрика | Формула | Источник | Частота |
|---------|---------|----------|---------|
| **Incoming Volume** | `count(created_at in period)` | ticket_system | ежедневно |
| **Resolved Volume** | `count(resolved_at in period)` | ticket_system | ежедневно |
| **Backlog** | `Incoming - Resolved` (накопленно) | ticket_system | ежедневно |
| **Reopen Rate** | `count(reopened) / count(resolved)` | ticket_system | еженедельно |

### 2.3. Метрики качества процесса

| Метрика | Формула | Описание |
|---------|---------|----------|
| **FCR (First Contact Resolution)** | `resolved_on_first_response / total_resolved` | Заявка закрыта после первого ответа оператора/бота без эскалации |
| **Escalation Rate** | `escalated_to_specialist / total_tickets` | Доля, ушедшая на 2-ю линию |
| **Reassignment Rate** | `reassigned_count / total_tickets` | Доля переназначений между очередями |
| **Clarification Cycles** | `mean(clarification_rounds)` | Среднее число циклов уточнения |
| **Automation Coverage** | `auto_resolved / total_tickets` | Доля, решённая без участия оператора |

---

## 3. Метрики автоматизации (AI-агент)

| Метрика | Формула / Описание | Целевое значение |
|---------|-------------------|------------------|
| **Classification Accuracy** | `correct_category / total_classified` (по размеченной выборке) | ≥ 92% |
| **Critical Detection Recall** | `detected_critical / actual_critical` | ≥ 95% |
| **Rights Change Detection Precision** | `true_rights_change / detected_rights_change` | ≥ 95% |
| **KB Search Recall@3** | `relevant_in_top3 / total_with_solution` | ≥ 85% |
| **Draft Acceptance Rate** | `operator_approved / total_drafts` | ≥ 70% |
| **Auto-closure Rate (no confirmation)** | `closed_no_confirmation / total_closed` | ≤ 10% |
| **Hallucination Rate** | `unsupported_claims / total_drafts` (аудит) | 0% |

---

## 4. Метрики по категориям (breakdown)

Разрез для выявления проблемных зон:

| Разрез | Метрики |
|--------|---------|
| **По категории** (critical / rights_change / standard) | Volume, TTR, FCR, Escalation Rate |
| **По каналу** (email / web_form) | TTFR, Volume, Automation Coverage |
| **По очереди/специалисту** | Load, TTR, Reassign Rate |
| **По времени** (час / день недели) | Volume pattern, SLA breach by hour |
| **По приоритету** (P1/P2/P3) | SLA Compliance, TTR |

---

## 5. Метрики пилота (KPI для принятия решения о масштабировании)

| KPI | Baseline (AS-IS) | Target (TO-BE) | Measurement Period |
|-----|------------------|----------------|-------------------|
| MTTR | ~12 часов | ≤ 4 часа | 2 недели пилота |
| FCR | ~45% | ≥ 75% | 2 недели пилота |
| SLA Compliance | ~70% | ≥ 95% | 2 недели пилота |
| Agent Time per Ticket | 12 мин | ≤ 8 мин | 2 недели пилота |
| Automation Coverage | 0% | ≥ 40% | 2 недели пилота |
| Critical Miss Rate | — | 0% | 2 недели пилота |
| CSAT | — | ≥ 4.2 | Опрос после пилота |

---

По модели ДЗ2 при 400 заявках в месяц снижение активного времени с 12 до 8 минут освобождает 26,7 часа первой линии в месяц. Это расчётная оценка. На пилоте сравниваются две недели до и после внедрения по сопоставимым категориям. Для подтверждённых решений цель — снижение медианы времени до подтверждения на 20% при сохранении доли подтверждений и без роста повторных открытий. Для классификатора дополнительно проверяется Macro-F1 ≥ 0,85 на отложенной разметке.

## 6. Источники данных и расчёт

| Таблица / Источник | Поля | Обновление |
|-------------------|------|------------|
| `tickets` (ticket system) | id, created_at, assigned_at, first_response_at, resolved_at, closed_at, status, category, priority, queue, assignee, channel, source_message_id | Real-time (CDC / API) |
| `ticket_events` | ticket_id, event_type, timestamp, actor, details | Real-time |
| `ai_agent_logs` | ticket_id, skill, input, output, confidence, processing_time, operator_action (approved/rejected/edited) | Real-time |
| `kb_search_logs` | ticket_id, query, results, selected_article, relevance_score | Real-time |
| `sla_calendar` | business_hours, holidays, timezone | Static (monthly update) |
| `survey_responses` | ticket_id, csat_score, comment, timestamp | On event |

Дашборд использует синтетические заявки и календарные часы. Базовые значения AS-IS — рабочие гипотезы для проверки на истории обращений. Для пилота предусмотрен следующий порядок. **Расчёт рабочего времени:** все временные метрики (TTFR, TTR) считаются в **business hours** по календарю `sla_calendar` (исключаем ночи, выходные, праздники).

---

## 7. Визуализация (дашборд)

Дашборд реализован на **Streamlit** (файл `dashboard.py`), разделы:

1. **Overview** — KPI карточки (Volume, MTTR, TTFR, FCR, SLA, Automation Coverage) + тренды 14 дней
2. **Volume & Flow** — входящий/исходящий поток, баклог, распределение по категориям/каналам
3. **Time Metrics** — TTFR и TTR (boxplots + percentiles P50/P90/P99)
4. **Quality** — FCR, Escalation Rate, Reassign Rate, Clarification Cycles
5. **Automation** — Coverage, Classification Accuracy, Draft Acceptance, KB Recall@3
6. **SLA** — Compliance по приоритетам, Overdue breakdown, Breach reasons
7. **Agents** — нагрузка по очередям, TTR per agent, тепловая карта нагрузки по очередям
8. **Drill-down** — фильтры: дата, категория, канал, приоритет

**Публикация:** Streamlit Community Cloud (public link) или локально `streamlit run dashboard.py`.

---

## 8. Алерты (автоматические уведомления)

| Условие | Канал | Частота проверки |
|---------|-------|------------------|
| Overdue > 5% | Telegram / Slack | каждые 15 мин |
| SLA Compliance < 90% за час | Telegram | ежечасно |
| Critical Miss (AI не детектировал) | Email на-call | сразу при событии |
| Volume spike > 2σ от медианы | Slack | каждые 30 мин |
| Automation Accuracy < 85% (rolling 1h) | Slack | ежечасно |

---

В демонстрации журнал содержит этап ошибки и исход повтора для каждой синтетической заявки. Доля сбоев — число уникальных заявок с ошибкой на первой попытке, делённое на число заявок в выбранной когорте. Во вкладке Automation оператор видит ID, очередь и этап заявок, которые не восстановились после повтора. Для пилота эти поля поступают из журнала исполнений n8n. Уведомления в таблице выше описывают проект пилота.

## 9. Ответственные и владельцы метрик

| Метрика | Владелец | Ответственный за данные |
|---------|----------|------------------------|
| MTTR, TTR, TTFR | Руководитель поддержки | Data Engineer |
| FCR, Escalation Rate | Team Lead 1st Line | Data Analyst |
| Automation метрики | ML Engineer / Product Owner | ML Engineer |
| SLA Compliance | Service Delivery Manager | Data Engineer |
| Volume, Backlog | Operations Manager | Data Analyst |

---

## 10. История изменений

| Версия | Дата | Автор | Изменения |
|--------|------|-------|-----------|
| 1.0 | 2026-12-11 | Кирилл Волосников | Первая версия на основе TO-BE процесса HW2 |