import ast
import json
import re

import requests
from typing import List, Optional, Callable, Dict


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL      = "mistral"


def _build_prompt(
    language: str,
    goal: str,
    criteria_info: str,
    ranking_info: str
) -> str:

    if language == "fr":
        return f"""Vous êtes un expert en Analyse Hiérarchique des Procédés (AHP) et en aide à la décision multicritère.

Objectif de décision : « {goal} »

POIDS DES CRITÈRES (plus le poids est élevé, plus le critère est important) :
{criteria_info}

CLASSEMENT FINAL DES ALTERNATIVES :
{ranking_info}

Rédigez une explication claire et professionnelle en 3 à 5 paragraphes couvrant :
1. Pourquoi l'alternative classée première a obtenu le meilleur résultat
2. Quels critères ont eu le plus grand impact sur la décision
3. Les compromis clés entre les 2 ou 3 premières alternatives
4. Des recommandations ou mises en garde pour le décideur

Citez les noms et les chiffres réels. Répondez UNIQUEMENT en français."""

    if language == "ar":
        return f"""أنت خبير في طريقة التحليل الهرمي (AHP) ودعم القرار متعدد المعايير.

هدف القرار: « {goal} »

أوزان المعايير (كلما زاد الوزن، زادت أهمية المعيار):
{criteria_info}

الترتيب النهائي للبدائل:
{ranking_info}

اكتب شرحاً واضحاً واحترافياً في 3 إلى 5 فقرات يتناول:
1. لماذا حصلت البديل الأول على أعلى تقييم
2. أي المعايير كان لها التأثير الأكبر على القرار
3. المقايضات الرئيسية بين أفضل 2 أو 3 بدائل
4. توصيات أو تحفظات للمسؤول عن القرار

استشهد بالأسماء والأرقام الفعلية. أجب باللغة العربية الفصحى فقط."""

    # Default: English
    return f"""You are an expert in the Analytic Hierarchy Process (AHP) and multi-criteria decision analysis.

Decision goal: "{goal}"

CRITERIA WEIGHTS (higher = more important):
{criteria_info}

FINAL RANKING:
{ranking_info}

Write a clear professional explanation in 3 to 5 paragraphs covering:
1. Why the top-ranked alternative won
2. Which criteria had the biggest impact on the decision
3. Key trade-offs between the top 2 or 3 alternatives
4. Recommendations or caveats for the decision-maker

Reference actual names and numbers. Reply in English only."""


class LLMService:

    def generate_criteria(self, goal: str, count: int = 6) -> List[str]:
        return generate_criteria(goal, count)

    def _call_ollama(self, prompt: str, stream: bool = False,
                     on_token: Optional[Callable[[str], None]] = None) -> str:
        payload = {"model": MODEL, "prompt": prompt, "stream": stream}
        try:
            response = requests.post(OLLAMA_URL, json=payload,
                                     stream=stream, timeout=180)
            response.raise_for_status()
            if stream:
                full = ""
                for line in response.iter_lines():
                    if line:
                        chunk = json.loads(line.decode("utf-8"))
                        tok = chunk.get("response", "")
                        full += tok
                        if on_token:
                            on_token(tok)
                        if chunk.get("done", False):
                            break
                return full
            return response.json().get("response", "")
        except requests.exceptions.ConnectionError:
            return "[ERROR] Cannot connect to Ollama. Make sure it is running at localhost:11434."
        except requests.exceptions.Timeout:
            return "[ERROR] Request timed out."
        except Exception as e:
            return f"[ERROR] {e}"


    def verify_criteria_consistency(
        self,
        goal: str,
        criteria: List[str],
        questions: List[Dict],
        cr: float,
        ci: float,
        on_token: Optional[Callable[[str], None]] = None
    ) -> str:
        comparisons = "\n".join(
            f'  • "{q["a"]}" vs "{q["b"]}"  →  {q["value"]:.3f}x'
            for q in questions
        )
        prompt = f"""You are an AHP expert.

Decision goal: "{goal}"

PAIRWISE ANSWERS:
{comparisons}

Consistency ratio: CR={cr:.4f} (threshold = 0.10)

Reply with EXACTLY one line, nothing else:
- If CR <= 0.10: "✓ CONSISTENT — CR = {cr:.4f}"
- If CR >  0.10: "✗ INCONSISTENT — CR = {cr:.4f}. Revisit: [name the single most contradictory pair]"

One line only. No explanation. No paragraphs."""

        return self._call_ollama(prompt, stream=False)


    def explain_results(
        self,
        goal: str,
        criteria: List[str],
        criteria_weights: List[float],
        alternatives: List[str],
        scores: List[float],
        ranking: list,
        language: str = "en",
        on_token: Optional[Callable[[str], None]] = None
    ) -> str:

        criteria_info = "\n".join(
            f"  - {c}: {w:.4f}" for c, w in zip(criteria, criteria_weights)
        )
        ranking_info = "\n".join(
            f"  {r}. {name}: {score:.4f}" for r, name, score in ranking
        )

        prompt = _build_prompt(language, goal, criteria_info, ranking_info)
        return self._call_ollama(prompt, stream=True, on_token=on_token)


def parse_criteria(text: str, limit: int = 8) -> List[str]:
    """Turn the model's reply into a clean list of criterion names.

    The reply is untrusted text, so it is parsed with ast.literal_eval
    (which only accepts Python literals) and never executed.
    """
    text = (text or "").strip()

    match = re.search(r"\[.*?\]", text, re.DOTALL)
    if match:
        try:
            parsed = ast.literal_eval(match.group(0))
            if isinstance(parsed, list):
                items = [str(item).strip() for item in parsed if str(item).strip()]
                return _dedupe(items)[:limit]
        except (ValueError, SyntaxError):
            pass

    # Fallback: one criterion per line, e.g. "1. Cost" or "- Quality"
    items = []
    for line in text.splitlines():
        cleaned = re.sub(r"^\s*(?:[-•*]|\d+[.)])\s*", "", line).strip().strip('"\'').strip()
        if cleaned and len(cleaned) <= 60 and not any(ch in cleaned for ch in "[](){}"):
            items.append(cleaned)
    return _dedupe(items)[:limit]


def _dedupe(items: List[str]) -> List[str]:
    seen, result = set(), []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def _criteria_prompt(goal: str, count: int) -> str:
    return f"""You are an expert in decision making (AHP).

Given this goal:
"{goal}"

Generate a list of {count} relevant decision criteria.

Rules:
- Short names (2-4 words)
- Clear and professional
- No explanations
- Return ONLY a Python list of strings

Example:
["Cost", "Quality", "Delivery Time"]
"""


def generate_criteria(goal: str, count: int = 6) -> List[str]:
    """Ask the local model for criteria. Raises RuntimeError if Ollama is unavailable."""
    reply = LLMService()._call_ollama(_criteria_prompt(goal, count))
    if reply.startswith("[ERROR]"):
        raise RuntimeError(reply.replace("[ERROR] ", ""))
    return parse_criteria(reply, limit=max(count, 2))
