"""검수기 자체 테스트: 깨끗한 합성 문장 3개 + 심은 오류 검출률.
픽스처는 검수기 동작 확인용 손작성 문장(공지 본문 아님, 일본어는 사람 검증 안 함).
실행: PYTHONIOENCODING=utf-8 python scripts/test_checker.py
"""
import copy
from checker import check_notice, load_glossary, nums, placeholders_match
from measure import score_translation

G = load_glossary()

CLEAN = [
    {"id": "A", "en": "Each trainer receives 3 Potion at 10:00 on 2026-12-01.",
     "terms": ["potion"],
     "tr": {"ko": "트레이너 한 명당 2026-12-01 10:00에 상처약 3개를 받습니다.",
            "ja": "トレーナー1人につき2026-12-01 10:00にキズぐすりを3個受け取れます。",
            "es": "Cada entrenador recibe 3 Poción a las 10:00 del 2026-12-01."}},
    {"id": "B", "en": "Full Restore drop rates: 40%, 35%, 25%.",
     "terms": ["full-restore"], "prob": True,
     "tr": {"ko": "회복약 드롭 확률: 40%, 35%, 25%.",
            "ja": "かいふくのくすりのドロップ確率: 40%, 35%, 25%。",
            "es": "Probabilidades de Restaurar Todo: 40%, 35%, 25%."}},
    {"id": "C", "en": "Buy Potion for 200 coins, up to 5 per day.",
     "terms": ["potion"],
     "tr": {"ko": "상처약을 200코인에 하루 최대 5개까지 살 수 있습니다.",
            "ja": "キズぐすりを200コインで、1日に最大5個まで購入できます。",
            "es": "Compra Poción por 200 monedas, hasta 5 al día."}},
]
LIMITS = {"ko": 60, "ja": 60, "es": 80}

# 표기만 다른 정상 번역: (설명, 언어, 영어 원문, 번역, 확률 표인가)
SAME = [
    ("ja 午前12時 = 00:00", "ja", "Maintenance starts at 00:00.", "午前12時にメンテナンスを開始します。", False),
    ("ja 午後12時 = 12:00", "ja", "Maintenance starts at 12:00.", "午後12時にメンテナンスを開始します。", False),
    ("ja 한자만 있는 공지", "ja", "Sale period: 2026-12-03.", "販売期間：2026年12月3日。", False),
    ("es 고유 명사로 한자 일부", "es", "Play 原神 today.", "Juega a 原神 hoy.", False),
    ("es 소수 쉼표", "es", "Rates: 33.3%, 33.3%, 33.4%.", "Probabilidades: 33,3 %, 33,3 %, 33,4 %.", True),
    ("es 시간 단위 segundo", "es", "Wait 1 second.", "Espera 1 segundo.", False),
    ("es 초당 por segundo", "es", "Recover 5 per second.", "Recupera 5 por segundo.", False),
    ("es 서수 por segunda vez", "es", "Win for the 2nd time.", "Gana por segunda vez.", False),
    ("es 서수 por segundo lugar", "es", "Reward for 2nd place.", "Recompensa por segundo lugar.", False),
    ("es 숫자 뒤의 서수", "es", "Receive 1 2nd prize.", "Recibe 1 segundo premio.", False),
    ("es 서수 segundo", "es", "Reward for rank 2.", "Recompensa por el segundo lugar.", False),
]


def base(i):
    return copy.deepcopy(next(c for c in CLEAN if c["id"] == i))


def planted():
    """(설명, 기대 종류, 변형된 공지)"""
    out = []
    def mut(desc, kind, i, fn):
        n = base(i); fn(n); out.append((desc, kind, n))
    mut("ko 용어를 일반 번역(포션)으로", "term", "A", lambda n: n["tr"].__setitem__("ko", n["tr"]["ko"].replace("상처약", "포션")))
    mut("ja 용어를 ポーション으로", "term", "A", lambda n: n["tr"].__setitem__("ja", n["tr"]["ja"].replace("キズぐすり", "ポーション")))
    mut("es 용어를 Poción 아닌 Pocion(악센트 누락)으로", "term", "A", lambda n: n["tr"].__setitem__("es", n["tr"]["es"].replace("Poción", "Pocion")))
    mut("ko 개수 3 -> 5", "number", "A", lambda n: n["tr"].__setitem__("ko", n["tr"]["ko"].replace("3개", "5개")))
    mut("ja 시각 10:00 -> 11:00", "number", "A", lambda n: n["tr"].__setitem__("ja", n["tr"]["ja"].replace("10:00", "11:00")))
    mut("es 날짜 12-01 -> 12-10", "number", "A", lambda n: n["tr"].__setitem__("es", n["tr"]["es"].replace("12-01", "12-10")))
    mut("ko 가격 200 -> 20", "number", "C", lambda n: n["tr"].__setitem__("ko", n["tr"]["ko"].replace("200", "20")))
    mut("ja 번역 누락(빈 문자열)", "missing", "C", lambda n: n["tr"].__setitem__("ja", ""))
    mut("es 칸에 한국어가 들어감", "missing", "C", lambda n: n["tr"].__setitem__("es", n["tr"]["ko"]))
    mut("ja 칸에 중국어(간체) 문장이 들어감", "missing", "C", lambda n: n["tr"].__setitem__("ja", "服务器维护时间：2026年12月3日"))
    mut("es 칸에 한자만 있음", "missing", "C", lambda n: n["tr"].__setitem__("es", "販売期間：2026年12月3日"))
    mut("ko 확률 합 100 -> 95(25 -> 20)", "prob", "B", lambda n: n["tr"].__setitem__("ko", n["tr"]["ko"].replace("25%", "20%")))
    mut("es 자리표시자 [[T1]] 잔존", "leftover", "C", lambda n: n["tr"].__setitem__("es", n["tr"]["es"].replace("Poción", "[[T1]]")))
    mut("ko 글자 넘침(60자 초과)", "overflow", "C", lambda n: n["tr"].__setitem__("ko", n["tr"]["ko"] + " 많이 많이 많이 많이 많이 많이 많이 많이 많이 많이 많이"))
    mut("es 공식명은 더 긴 단어의 일부", "term", "C",
        lambda n: n["tr"].__setitem__("es", n["tr"]["es"].replace("Poción", "Superpoción")))
    mut("ko 가격과 일일 한도 교환(숫자 목록은 동일)", "number", "C",
        lambda n: n["tr"].__setitem__("ko", n["tr"]["ko"].replace("200코인", "5코인").replace("5개", "200개")))
    mut("es 자리표시자 변조 후 잔존", "leftover", "C",
        lambda n: n["tr"].__setitem__("es", n["tr"]["es"].replace("Poción", "［［t 1］］")))
    return out


def main():
    print("== 깨끗한 문장(오탐 확인)")
    fp = 0
    for c in CLEAN:
        iss = check_notice(c, G, LIMITS)
        fp += len(iss)
        print(c["id"], "이슈", len(iss), iss if iss else "")
    print("오탐", fp, "건\n== 심은 오류")
    caught = 0
    cases = planted()
    for desc, kind, n in cases:
        iss = check_notice(n, G, LIMITS)
        hit = any(x["kind"] == kind for x in iss)
        caught += hit
        print("검출" if hit else "놓침", "|", kind, "|", desc, "|", [x["kind"] for x in iss])
    tagged = base("A")["en"].replace("Potion", "[[T1]]")
    token_cases = [
        ("정상", tagged, True),
        ("누락", tagged.replace("[[T1]]", ""), False),
        ("중복", tagged + " [[T1]]", False),
        ("변조", tagged.replace("[[T1]]", "[[t 1]]"), False),
        ("다른 토큰 추가", tagged + " [[T2]]", False),
        ("가짜 토큰 추가", tagged + " ［［T1］］", False),
    ]
    passed = 0
    for label, text, expected in token_cases:
        score = score_translation(text, "상처약", "ko", (), tagged)
        hit = score["match"] == expected
        passed += hit
        print("통과" if hit else "실패", "| 자리표시자", label)
    repeated = placeholders_match("[[T1]] {SERVICE} [[T1]]", "{SERVICE} [[T1]] [[T1]]")
    service_missing = not placeholders_match("[[T1]] {SERVICE}", "[[T1]]")
    term_cases = [
        ("ko", "상처약", "상처약+ 3개", ("상처약+",), False),
        ("ja", "応急薬", "応急薬グレートを5個", ("応急薬グレート",), False),
        ("es", "Meganutrientes", "Lleva Mega Nutrientes.", (), True),
        ("es", "Megabomba de barril", "Recibe Mega Bomba de Barril.", (), True),
        ("es", "Red", "Arch-tempered otorga Net x3.", (), False),
        ("es", "Helechoflor", "El helecho floral se añadirá.", (), False),
        ("es", "Hierba", "Recibe 3 hierbas.", (), False),
        ("es", "Hierba", "Recibe 3 Hierba.", (), True),
    ]
    for lang, official, text, names, expected in term_cases:
        hit = score_translation(text, official, lang, names)["match"] == expected
        passed += hit
        print("통과" if hit else "실패", "| 공식명", official, "|", text)
    passed += sum((repeated, service_missing))
    for label, lang, en, text, prob in SAME:
        found = [x for x in check_notice({"en": en, "terms": [], "tr": {lang: text}, "prob": prob}, G) if x["lang"] == lang]
        passed += not found
        print("실패" if found else "통과", "| 같은 뜻", label, found or "")
    grouped = nums("1,000,000") == nums("1000000") and nums("1,000") == nums("1000") != nums("10000")
    passed += grouped
    print("통과" if grouped else "실패", "| 천 단위 쉼표")
    total = len(token_cases) + len(term_cases) + len(SAME) + 3
    print(f"== 검출 {caught}/{len(cases)}, 오탐 {fp}, 추가 판정 {passed}/{total}")
    return int(fp > 0 or caught != len(cases) or passed != total)



if __name__ == "__main__":
    raise SystemExit(main())
