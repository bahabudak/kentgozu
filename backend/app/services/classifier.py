from dataclasses import dataclass

from app.schemas import ClassificationResult
from app.services.priority import urgency_level_from_score


@dataclass(frozen=True)
class _KeywordRule:
    keywords: tuple[str, ...]
    category_code: str
    urgency_score: int
    hazards: tuple[str, ...]
    title: str


_KEYWORD_RULES: tuple[_KeywordRule, ...] = (
    _KeywordRule(
        keywords=("rögar", "rogar", "mazgal", "kapak açık", "açık kapak"),
        category_code="OPEN_MANHOLE",
        urgency_score=90,
        hazards=("yaya düşme riski", "araç hasarı"),
        title="Açık veya kırık rögar kapağı",
    ),
    _KeywordRule(
        keywords=("su borusu", "su patla", "boru patla", "su kaça", "su fışkır"),
        category_code="WATER_PIPE_BURST",
        urgency_score=85,
        hazards=("su israfı", "yol çökmesi riski"),
        title="Su borusu patlağı",
    ),
    _KeywordRule(
        keywords=("kanalizasyon", "lağım", "lagim", "pis su"),
        category_code="SEWAGE_OVERFLOW",
        urgency_score=80,
        hazards=("halk sağlığı riski", "kötü koku"),
        title="Kanalizasyon taşması",
    ),
    _KeywordRule(
        keywords=("devrilmiş ağaç", "ağaç devril", "kırık dal", "dal düş"),
        category_code="FALLEN_TREE",
        urgency_score=70,
        hazards=("yolu kapatıyor", "düşme riski"),
        title="Devrilmiş ağaç veya kırık dal",
    ),
    _KeywordRule(
        keywords=("levha", "trafik işaret", "tabela"),
        category_code="TRAFFIC_SIGN",
        urgency_score=50,
        hazards=("trafik güvenliği riski"),
        title="Hasarlı trafik levhası",
    ),
    _KeywordRule(
        keywords=("çukur", "cukur", "asfalt", "bozuk yol"),
        category_code="POTHOLE",
        urgency_score=45,
        hazards=("araç hasarı", "sürüş güvenliği"),
        title="Yol çukuru / bozuk asfalt",
    ),
    _KeywordRule(
        keywords=("çöp", "cop", "konteyner"),
        category_code="GARBAGE_OVERFLOW",
        urgency_score=40,
        hazards=("çevre kirliliği", "koku"),
        title="Taşan çöp konteyneri",
    ),
    _KeywordRule(
        keywords=("kaldırım", "kaldirim", "parke taş"),
        category_code="SIDEWALK_DAMAGE",
        urgency_score=35,
        hazards=("yaya takılma riski"),
        title="Hasarlı kaldırım",
    ),
    _KeywordRule(
        keywords=("moloz", "kaçak atık", "hafriyat"),
        category_code="ILLEGAL_DUMPING",
        urgency_score=35,
        hazards=("çevre kirliliği"),
        title="Kaçak moloz veya atık dökümü",
    ),
    _KeywordRule(
        keywords=("lamba", "sokak lambası", "aydınlatma", "karanlık"),
        category_code="STREETLIGHT",
        urgency_score=30,
        hazards=("görüş ve güvenlik zafiyeti"),
        title="Yanmayan sokak lambası",
    ),
    _KeywordRule(
        keywords=("bank", "oyun park", "salıncak", "kaydırak"),
        category_code="PARK_EQUIPMENT",
        urgency_score=30,
        hazards=("park ekipmanı hasarı"),
        title="Hasarlı park ekipmanı",
    ),
)

_RULE_BY_CODE = {rule.category_code: rule for rule in _KEYWORD_RULES}


def classify_report(
    description: str | None,
    *,
    category_hint: str | None = None,
    has_photo: bool = False,
) -> ClassificationResult:
    """Bildirim metninden kategori ve aciliyet çıkaran modüler sınıflandırma taslağı.

    TODO (Sprint 2): ANTHROPIC_API_KEY tanımlandığında Claude API (`messages.parse`)
    ile fotoğraf + metin sınıflandırması bu fonksiyon içinden çağrılacak.
    """
    if category_hint and category_hint.upper() in _RULE_BY_CODE:
        rule = _RULE_BY_CODE[category_hint.upper()]
        summary = (description or rule.title).strip()
        return ClassificationResult(
            is_valid_report=True,
            category_code=rule.category_code,  # type: ignore[arg-type]
            urgency_score=rule.urgency_score,
            urgency_level=urgency_level_from_score(rule.urgency_score),
            hazards=list(rule.hazards),
            title=rule.title[:80],
            summary=summary,
            confidence=0.9,
        )

    text = (description or "").lower()
    for rule in _KEYWORD_RULES:
        if any(keyword in text for keyword in rule.keywords):
            return ClassificationResult(
                is_valid_report=True,
                category_code=rule.category_code,  # type: ignore[arg-type]
                urgency_score=rule.urgency_score,
                urgency_level=urgency_level_from_score(rule.urgency_score),
                hazards=list(rule.hazards),
                title=rule.title[:80],
                summary=(description or rule.title).strip(),
                confidence=0.82 if has_photo else 0.75,
            )

    fallback_summary = (description or "Fotoğraflı bildirim (manuel inceleme bekliyor)").strip()
    return ClassificationResult(
        is_valid_report=True,
        category_code="OTHER",
        urgency_score=25,
        urgency_level=urgency_level_from_score(25),
        hazards=[],
        title=fallback_summary[:80],
        summary=fallback_summary,
        confidence=0.45,
    )
