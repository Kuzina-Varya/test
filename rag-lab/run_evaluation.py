import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from assistant import Evaluation, ROOT, Search, load_json, run_batch


async def main():
    parser = argparse.ArgumentParser(description='Два прогона RAG на одном наборе вопросов.')
    parser.add_argument('--output', type=Path, default=ROOT / 'results')
    args = parser.parse_args()
    cases = load_json(ROOT / 'questions.json')
    try:
        evaluation = Evaluation()
    except ValueError as error:
        parser.exit(2, f'{error}\n')
    search = Search()
    run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output = args.output / run_id
    output.mkdir(parents=True, exist_ok=False)
    failures = 0
    for top_k in (1, 3):
        report = await run_batch(
            search, evaluation, cases, top_k,
            lambda index, total: print(f'top_k={top_k}: {index}/{total}', flush=True),
        )
        path = output / f'top_k_{top_k}.json'
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        print(path, flush=True)
        failures += sum(bool(row['errors']) for row in report['results'])
    return int(failures > 0)


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
