from app.evaluation.dataset import QAItem
from app.rag.pipeline import RAGPipeline


def collect_samples(pipeline: RAGPipeline, items: list[QAItem], mode: str, top_k: int) -> list[dict]:
    samples = []
    for item in items:
        result = pipeline.answer(item.question, mode=mode, top_k=top_k)
        samples.append({
            "id": item.id,
            "user_input": item.question,
            "response": result.answer,
            "retrieved_contexts": [chunk.chunk.text for chunk in result.retrieved],
            "reference": item.reference_answer,
        })
    return samples


def score_with_ragas(samples: list[dict], gemini_api_key: str, gemini_model: str, embedding_model: str) -> dict:
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_huggingface import HuggingFaceEmbeddings
        from ragas import EvaluationDataset, evaluate
        from ragas.embeddings import LangchainEmbeddingsWrapper
        from ragas.llms import LangchainLLMWrapper
        from ragas.metrics import (
            Faithfulness,
            LLMContextPrecisionWithReference,
            LLMContextRecall,
            ResponseRelevancy,
        )
    except ImportError as exc:
        raise RuntimeError("Install requirements-dev.txt (ragas and LangChain integrations) before running RAGAS.") from exc

    judge = LangchainLLMWrapper(ChatGoogleGenerativeAI(model=gemini_model, google_api_key=gemini_api_key, temperature=0))
    embeddings = LangchainEmbeddingsWrapper(HuggingFaceEmbeddings(model_name=embedding_model))
    dataset = EvaluationDataset.from_list([{k: v for k, v in sample.items() if k != "id"} for sample in samples])
    result = evaluate(
        dataset,
        metrics=[Faithfulness(), ResponseRelevancy(), LLMContextPrecisionWithReference(), LLMContextRecall()],
        llm=judge,
        embeddings=embeddings,
    )
    frame = result.to_pandas()
    excluded = {"user_input", "response", "retrieved_contexts", "reference"}
    score_columns = [col for col in frame.columns if col not in excluded]
    return {
        "per_question": frame.to_dict(orient="records"),
        "means": {col: float(frame[col].mean()) for col in score_columns},
    }
