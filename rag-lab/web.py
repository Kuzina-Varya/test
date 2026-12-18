import asyncio
import json

import streamlit as st

from assistant import METRICS, MODEL, ROOT, Evaluation, Search, load_json, run_batch


def show_result(row):
    st.subheader('Эталон')
    st.text(row['reference'])
    st.subheader('Ответ ассистента')
    if row['answer'] is None:
        st.error(row['errors']['answer'])
    else:
        st.text(row['answer'])
    st.subheader('Найденные фрагменты')
    if not row['fragments']:
        st.info('Поиск не нашёл фрагментов.')
    for position, fragment in enumerate(row['fragments'], start=1):
        st.markdown(f"**{position}. {fragment['title']}** (`{fragment['id']}`) · [Источник]({fragment['source']})")
        st.text(fragment['text'])
    st.subheader('Оценки')
    for key, label in METRICS.items():
        if key in row['errors']:
            st.error(f"{label}: {row['errors'][key]}")
        elif key == 'judge':
            st.metric(label, f"{row[key]['score']}/2")
            st.text(row[key]['explanation'])
        else:
            st.metric(label, f"{row[key]:.2f}")


def show_report(report):
    st.caption(f"{report['model']} · top_k = {report['top_k']}")
    rows = report['results']
    if len(rows) > 1:
        st.subheader('Сводка')
        st.table([
            {'Оценка': METRICS[key], 'Среднее': '-' if item['mean'] is None else f"{item['mean']:.2f}",
             'Рассчитано': f"{item['count']}/{len(rows)}"}
            for key, item in report['summary'].items()
        ])
        st.dataframe([
            {'ID': row['id'], 'Context Recall': row['context_recall'],
             'Faithfulness': row['faithfulness'], 'Судья': row['judge']['score'] if row['judge'] else None}
            for row in rows
        ], hide_index=True)
        idx = st.selectbox('Открыть результат вопроса', range(len(rows)),
                           format_func=lambda index: f"{rows[index]['id']} · {rows[index]['question']}",
                           key=f"detail-{report['created_at']}")
    else:
        idx = 0
    st.write(rows[idx]['question'])
    show_result(rows[idx])
    st.download_button('Скачать JSON', json.dumps(report, ensure_ascii=False, indent=2),
                       f"top_k_{report['top_k']}.json", 'application/json')


st.set_page_config(page_title='RAG по лабораторным')
st.title('RAG по лабораторным')
st.caption(f'Модель генерации и оценки — {MODEL}')
cases = load_json(ROOT / 'questions.json')
mode = st.radio('Режим', ['Вопрос из набора', 'Свой вопрос', 'Все 10 вопросов', 'Сохранённые прогоны'])
if mode == 'Сохранённые прогоны':
    paths = sorted((ROOT / 'results').glob('*/top_k_*.json'), reverse=True)
    if paths:
        path = st.selectbox('Прогон', paths, format_func=lambda p: str(p.relative_to(ROOT / 'results')))
        show_report(load_json(path))
    else:
        st.info('Сохранённые CLI-прогоны пока отсутствуют.')
    st.stop()

search = Search()
top_k = st.slider('top_k', min_value=1, max_value=len(search.fragments), value=1)
with st.form('evaluation'):
    if mode == 'Вопрос из набора':
        selected = st.selectbox('Вопрос', cases, format_func=lambda case: case['question'])
        chosen = [selected]
    elif mode == 'Свой вопрос':
        question = st.text_area('Вопрос').strip()
        reference = st.text_area('Эталонный ответ').strip()
        chosen = [{'id': 'custom', 'question': question, 'reference': reference}]
    else:
        chosen = cases
    submitted = st.form_submit_button('Запустить проверку')

if submitted:
    st.session_state.pop('report', None)
    if any(not case['question'] or not case['reference'] for case in chosen):
        st.error('Введите вопрос и эталонный ответ.')
    else:
        try:
            evaluation = Evaluation()
            with st.spinner('Выполняется проверка…'):
                bar = st.progress(0.0)
                report = asyncio.run(run_batch(search, evaluation, chosen, top_k,
                                               lambda index, total: bar.progress(index / total)))
                st.session_state['report'] = report
        except Exception as error:
            st.error(f'{type(error).__name__}: {error}')

if 'report' in st.session_state:
    show_report(st.session_state['report'])
