import json
import math
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from openai import OpenAI


def log_request(request: httpx.Request) -> None:
    # отладка работы с llm
    print(f"\n{request.method} {request.url}")

    headers = dict(request.headers)
    for name in ("authorization", "api-key"):
        if name in headers:
            headers[name] = "<скрыт>"
    print("Заголовки:", headers)

    try:
        body = json.loads(request.content)
        print("Тело:", json.dumps(body, ensure_ascii=False))
    except (json.JSONDecodeError, UnicodeDecodeError):
        print("Тело:", request.content)


http_client = httpx.Client(
    event_hooks={"request": [log_request]}
)

ROOT = Path(__file__).resolve().parent
INDEX_PATH = ROOT / "index.json"

INSTRUCTIONS = (
    "Отвечай по-русски. Если в запросе приведены фрагменты с идентификаторами, "
    "используй их как источники: указывай идентификаторы в квадратных скобках, "
    "например [F03]. Не добавляй к ним сведения, которых нет во фрагментах; "
    "если информации недостаточно, прямо скажи об этом. Если фрагменты не "
    "приведены, ответь на основе собственных знаний и обозначь возможную "
    "неуверенность."
)


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Не задана переменная {name} в файле .env")
    return value


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        raise ValueError("Размерности эмбеддингов не совпадают")

    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (norm_a * norm_b)


def get_answer(client: OpenAI, model: str, user_text: str) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": user_text},
        ],
    )

    return response.choices[0].message.content or ""


def main() -> None:
    load_dotenv(ROOT / ".env")

    cloud_folder = required_env("YANDEX_CLOUD_FOLDER")
    llm_model = f"gpt://{cloud_folder}/yandexgpt/latest"
    embedding_model = f"emb://{cloud_folder}/text-search-doc/latest"

    client = OpenAI(
        api_key=required_env("LLM_API_KEY"),
        base_url="https://llm.api.cloud.yandex.net/v1",
        http_client=http_client,
    )

    query_prefix = os.getenv("QUERY_PREFIX", "")

    if not INDEX_PATH.exists():
        raise FileNotFoundError(
            "Не найден index.json. Сначала запустите: python build_index.py"
        )

    with INDEX_PATH.open("r", encoding="utf-8") as index_file:
        records = json.load(index_file)

    if len(records) < 3:
        raise ValueError(
            "Для показа трёх фрагментов в индексе нужно не менее трёх записей"
        )

    question = input("Введите вопрос: ").strip()
    if not question:
        raise ValueError("Вопрос не должен быть пустым")

    query_response = client.embeddings.create(
        model=embedding_model,
        input=[f"{query_prefix}{question}"],
        encoding_format="float",
    )
    query_embedding = query_response.data[0].embedding

    ranked = []
    for record in records:
        score = cosine_similarity(query_embedding, record["embedding"])
        ranked.append((score, record))

    top_three = sorted(
        ranked,
        key=lambda item: item[0],
        reverse=True,
    )[:3]

    print("\nТри найденных фрагмента:")
    for score, record in top_three:
        print(f"\n[{record['id']}] сходство: {score:.3f}")
        print(f"Источник: {record['source']}")
        print(record["text"])

    context_parts = []
    for _, record in top_three:
        context_parts.append(
            f"[{record['id']}]\n"
            f"Источник: {record['source']}\n"
            f"{record['text']}"
        )

    context = "\n\n---\n\n".join(context_parts)

    rag_input = (
        f"Вопрос:\n{question}\n\n"
        f"Найденные фрагменты:\n{context}"
    )

    # Ответ с найденными фрагментами.
    rag_answer = get_answer(client, llm_model, rag_input)

    # Контрольный ответ без найденных фрагментов.
    baseline_input = f"Вопрос:\n{question}"
    baseline_answer = get_answer(client, llm_model, baseline_input)

    print("\nОтвет с материалами корпуса:")
    print(rag_answer)

    print("\nОтвет без материалов корпуса:")
    print(baseline_answer)

main()
