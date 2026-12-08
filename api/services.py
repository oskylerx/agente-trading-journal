"""
Servicios compartidos de inferencia NLP y estadísticas para la API REST y el Agente IA.

Permite reutilizar el pipeline serializado (`models_prod/pipeline_prod.joblib`) desde
`/api/v1/predict` y desde la herramienta `clasificar_bitacora` del agente sin duplicar
preprocesamiento ni contaminar `data/processed/journal_history.json`.
"""

from __future__ import annotations

import time
from typing import Any

from api.schemas import ExtractedTradingInfo, NLPStepBreakdown, TopTfidfFeature
from src.nlp.vectorizer import extract_top_tfidf_features


class PipelineNotLoadedError(RuntimeError):
    """Se lanza cuando el pipeline ML no está cargado en memoria."""


def run_nlp_prediction(pipeline: Any, text: str) -> dict[str, Any]:
    """
    Ejecuta inferencia completa (preprocesamiento, extracción estructurada, TF-IDF y ML)
    sobre el pipeline serializado sin efectos secundarios en el historial en disco.
    """
    if pipeline is None:
        raise PipelineNotLoadedError(
            "El modelo de Machine Learning no se encuentra cargado en el servidor."
        )

    t0 = time.perf_counter()

    preprocessor = pipeline.named_steps["preprocessor"]
    steps = preprocessor.explain_steps(text)
    entities = preprocessor.extract_trading_entities(text)

    pred_label = str(pipeline.predict([text])[0])

    prob_dict: dict[str, float] = {}
    confidence: float = 1.0
    if hasattr(pipeline, "predict_proba"):
        probs = pipeline.predict_proba([text])[0]
        classes = [str(c) for c in getattr(pipeline, "classes_", [])]
        for cls_name, p in zip(classes, probs):
            prob_dict[cls_name] = round(float(p), 4)
        confidence = prob_dict.get(pred_label, 1.0)
    else:
        prob_dict = {pred_label: 1.0}

    lemmas_text = " ".join(steps["lemmatized_or_stemmed"])
    raw_top_tfidf = extract_top_tfidf_features(pipeline, lemmas_text, top_k=8)
    top_tfidf = [
        TopTfidfFeature(term=item["term"], weight=item["weight"])
        for item in raw_top_tfidf
    ]

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    extracted_info = ExtractedTradingInfo(
        indicator=entities.get("indicator", "Price_Action"),
        indicator_code=entities.get("indicator_code", "Price_Action"),
        action=entities.get("action", "General"),
        market=entities.get("market", "Volatility 100"),
        timeframe=entities.get("timeframe", "No especificada"),
        operational_error=entities.get("operational_error", "Ninguno"),
        outcome_detected=entities.get("outcome_detected", "No especificado"),
    )

    pipeline_steps = NLPStepBreakdown(
        raw_text=steps["raw_text"],
        normalized=steps["normalized"],
        tokens=steps["tokens"],
        stopwords_removed=steps["stopwords_removed"],
        removed_stopwords_list=steps["removed_stopwords_list"],
        kept_negations=steps["kept_negations"],
        lemmatized_or_stemmed=steps["lemmatized_or_stemmed"],
        top_tfidf_features=top_tfidf,
        active_mode=steps.get("active_mode", "lemma"),
    )

    return {
        "text": text,
        "prediction": pred_label,
        "probabilities": prob_dict,
        "confidence": confidence,
        "extracted_trading_info": extracted_info,
        "pipeline_steps": pipeline_steps,
        "inference_time_ms": elapsed_ms,
    }

