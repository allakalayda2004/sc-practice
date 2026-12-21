import json
import os
import httpx
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


ROOT = Path(__file__).resolve().parent
CORPUS_PATH = ROOT / "corpus.json"
INDEX_PATH = ROOT / "index.json"
BATCH_SIZE = 1


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Не задана переменная {name} в файле .env")
    return value

def log_request(request: httpx.Request) -> None:
    # отладка работы с llm
    print(f"\n{request.method} {request.url}")

    headers = dict(request.headers)
    for name in ("authorization", "api-key"):
        if name in headers:
            headers[name] = "<скрыт>"
    print("Заголовки:", headers)

    try:
        print("Тело:", json.dumps(json.loads(request.content), ensure_ascii=False))
    except (json.JSONDecodeError, UnicodeDecodeError):
        print("Тело:", request.content)

http_client = httpx.Client(
    event_hooks={"request": [log_request]}
)

def main() -> None:
    load_dotenv(ROOT / ".env")

    api_key = required_env("LLM_API_KEY")
    base_url = required_env("LLM_BASE_URL")
    document_prefix = os.getenv("DOCUMENT_PREFIX", "")
    cloud_folder = required_env("YANDEX_CLOUD_FOLDER")

    client = OpenAI(api_key=api_key, base_url=base_url,  project=cloud_folder, http_client=http_client)

    with CORPUS_PATH.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list) or not records:
        raise ValueError("corpus.json должен содержать непустой список записей")

    ids = [record.get("id") for record in records]
    if any(not item for item in ids):
        raise ValueError("У каждой записи должен быть непустой id")
    if len(ids) != len(set(ids)):
        raise ValueError("В corpus.json обнаружены повторяющиеся id")

    for record in records:
        for field in ("text", "source"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                raise ValueError(f"У записи {record['id']} отсутствует поле {field}")

    embeddings_by_position = [None] * len(records)

    for start in range(0, len(records), BATCH_SIZE):
        batch = records[start:start + BATCH_SIZE]
        inputs = [
            document_prefix + record["text"]
            for record in batch
        ]

        record_text = records[start]["text"].encode('utf-8', 'ignore').decode('utf-8')
        model=f"emb://{cloud_folder}/text-search-doc/latest"
        url = base_url
        response = client.embeddings.create(
            model=model,
            input=record_text,
            encoding_format="float")

        for item in response.data:
            global_position = start + item.index
            embeddings_by_position[global_position] = item.embedding

    dimensions = set()

    for embedding in embeddings_by_position:
        if embedding is not None:
            dimensions.add(len(embedding))

    if any(embedding is None for embedding in embeddings_by_position):
        raise RuntimeError("Не для всех фрагментов получены эмбеддинги")
    if len(dimensions) != 1:
        raise RuntimeError(f"Размерности векторов различаются: {dimensions}")

    indexed_records = []
    for record, embedding in zip(records, embeddings_by_position):
        indexed_records.append({
            **record,
            "embedding": embedding,
        })

    with INDEX_PATH.open("w", encoding="utf-8") as file:
        json.dump(indexed_records, file, ensure_ascii=False, indent=2)

    print(f"Записей в корпусе: {len(records)}")
    print(f"Записей в индексе: {len(indexed_records)}")
    print(f"Размерность эмбеддинга: {next(iter(dimensions))}")
    print(f"Индекс сохранён в {INDEX_PATH}")

main()
