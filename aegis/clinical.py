"""Educational calculations shared by the native and PC views. No patient storage."""
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP, localcontext
import re


def _field(key, label, options=None):
    entry = dict(id=key, label=label)
    if options:
        entry["options"] = [list(pair) for pair in options]
    return entry


def _tool(key, title, fields, formula, population, limits, source, url, *, date="2026-12-29"):
    return dict(id=key, title=title, fields=fields, formula=formula, population=population,
                limits=limits, source=source, url=url, date=date)


def _gcs(key, label, responses):
    choices = [(str(len(responses) - i), text) for i, text in enumerate(responses)]
    return _field(key, label, choices + [("NT", "Não testável")])


_AGE = _field("age", "Idade em anos completos")
_WEIGHT = _field("weight", "Peso (kg)")
_HEIGHT = _field("height", "Altura (cm)")
_SEX = _field("sex", "Sexo na fórmula", [("F", "Feminino"), ("M", "Masculino")])
_CR = _field("cr", "Creatinina sérica (mg/dL)")
_YN = [("0", "Não"), ("1", "Sim")]
# Prefix exponents relative to the gram, litre or metre.
_UNITS = {
    "kg": ("g", 3), "g": ("g", 0), "mg": ("g", -3), "µg": ("g", -6),
    "L": ("L", 0), "mL": ("L", -3), "µL": ("L", -6),
    "m": ("m", 0), "cm": ("m", -2), "mm": ("m", -3),
}
_CHOICES = [(unit, unit) for unit in _UNITS]
_PRESSURE = [_field("sbp", "Pressão sistólica (mmHg)"), _field("dbp", "Pressão diastólica (mmHg)")]
_RATE = _field("hr", "Frequência cardíaca (bpm)")
_AHA = ("American Heart Association · Measurement of Blood Pressure in Humans",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC11409525/")
_CARDIAC = ("Patel et al. · Physiology, Cardiac Index", "https://www.ncbi.nlm.nih.gov/books/NBK539905/")
_TOOLS = (
    _tool("imc", "IMC", [_AGE, _WEIGHT, _HEIGHT],
          "IMC = peso em kg ÷ (altura em metros)².",
          "Adultos a partir de 20 anos, conforme o CDC.",
          "Medida de triagem. A composição corporal e a gestação limitam a interpretação.",
          "CDC · Adult BMI Categories", "https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html"),
    _tool("mosteller", "Superfície corporal · Mosteller", [_AGE, _WEIGHT, _HEIGHT],
          "SC = √(altura em cm × peso em kg ÷ 3600).",
          "Exercícios com adultos a partir de 18 anos.",
          "Estimativa antropométrica sensível a extremos de peso. Sem cálculo de dose.",
          "Mosteller · N Engl J Med, 1987 · PMID 3657876", "https://pubmed.ncbi.nlm.nih.gov/3657876/"),
    _tool("ckd_epi", "CKD-EPI 2021 · creatinina", [_AGE, _SEX, _CR],
          "TFGe = 142 × mín(r, 1)^α × máx(r, 1)^(−1,2) × 0,9938^idade. "
          "r = creatinina ÷ κ. Feminino usa κ = 0,7, α = −0,241 e fator adicional 1,012. "
          "Masculino usa κ = 0,9 e α = −0,302.",
          "Adultos ≥ 18 anos, creatinina estável padronizada por IDMS.",
          "Resultado indexado a 1,73 m². Evite extrapolar para lesão renal aguda, gestação ou massa muscular atípica.",
          "National Kidney Foundation · CKD-EPI 2021",
          "https://www.kidney.org/professionals/ckd-epi-creatinine-equation-2021"),
    _tool("cockcroft", "Cockcroft-Gault", [_AGE, _SEX, _WEIGHT, _CR],
          "ClCr = (140 − idade) × peso em kg ÷ (72 × creatinina em mg/dL). Multiplicar por 0,85 no sexo feminino.",
          "Adultos com creatinina estável. Exercícios restritos à faixa original de 18 a 92 anos.",
          "Depuração sem indexação. Usa o peso informado. Edema, obesidade e baixa massa muscular limitam a estimativa.",
          "Cockcroft e Gault · Nephron, 1976 · PMID 1244564", "https://pubmed.ncbi.nlm.nih.gov/1244564/"),
    _tool("glasgow", "Escala de Coma de Glasgow", [
        _gcs("eye", "Abertura ocular", ["Espontânea", "Ao som", "À pressão", "Ausente"]),
        _gcs("verbal", "Resposta verbal", ["Orientada", "Confusa", "Palavras", "Sons", "Ausente"]),
        _gcs("motor", "Melhor resposta motora", ["Obedece a comandos", "Localiza", "Flexão normal",
                                                "Flexão anormal", "Extensão", "Ausente"])],
          "Somar abertura ocular (1–4), resposta verbal (1–5) e motora (1–6). Total de 3 a 15.",
          "Avaliação da consciência em adultos.",
          "Sedação, intubação ou trauma podem impedir a avaliação. Marque NT para componente não testável.",
          "University of Glasgow · Escala de Coma de Glasgow",
          "https://www.glasgowcomascale.org/downloads/GCS-Assessment-Aid-Portuguese.pdf"),
    _tool("curb65", "CURB-65", [
        _AGE, _field("confusion", "Desorientação nova ou AMT ≤ 8", _YN),
        _field("urea", "Ureia (mmol/L)"), _field("rr", "Frequência respiratória (irpm)"),
        _field("sbp", "Pressão sistólica (mmHg)"), _field("dbp", "Pressão diastólica (mmHg)")],
          "Um ponto por critério. Confusão, ureia > 7 mmol/L, frequência ≥ 30 irpm, "
          "sistólica < 90 ou diastólica ≤ 60 mmHg e idade ≥ 65 anos. A pressão soma até um ponto.",
          "Adultos com pneumonia adquirida na comunidade avaliados no hospital.",
          "Informe ureia em mmol/L. Valores em mg/dL exigem conversão prévia. Comorbidades e gestação influem no risco.",
          "NICE · Pneumonia NG250, quadro 2", "https://www.nice.org.uk/guidance/ng250/resources/pneumonia-diagnosis-and-management-pdf-66144010347205#page=12"),
    _tool("cha2ds2_vasc", "CHA₂DS₂-VASc", [
        _AGE, _SEX, _field("hf", "Insuficiência cardíaca congestiva", _YN),
        _field("htn", "Hipertensão arterial", _YN), _field("dm", "Diabetes mellitus", _YN),
        _field("stroke", "AVC, AIT ou embolia sistêmica prévios", _YN),
        _field("vascular", "Doença vascular", _YN)],
          "Idade de 65 a 74 anos soma 1 ponto e ≥ 75 soma 2. AVC, AIT ou embolia prévios somam 2 no total. "
          "Cada outro fator e o sexo feminino somam 1 ponto.",
          "Adultos com fibrilação atrial. Versão CHA₂DS₂-VASc, com componente de sexo.",
          "O sexo feminino é modificador de risco. O total isolado não define conduta. "
          "Considere como exemplos vasculares infarto prévio e doença arterial periférica.",
          "ACC/AHA/ACCP/HRS · Diretriz de fibrilação atrial, 2023",
          "https://pmc.ncbi.nlm.nih.gov/articles/PMC11104284/"),
    _tool("wells", "Wells · TEP", [
        _field("dvt", "Sinais e sintomas de TVP", _YN),
        _field("alternative", "TEP mais provável que outra causa", _YN),
        _field("hr", "Frequência cardíaca (bpm)"),
        _field("immobility", "Imobilização > 3 dias ou cirurgia nas últimas 4 semanas", _YN),
        _field("previous", "TVP ou TEP anteriores", _YN),
        _field("hemoptysis", "Hemoptise", _YN),
        _field("cancer", "Neoplasia em tratamento, tratada nos últimos 6 meses ou em cuidados paliativos", _YN)],
          "TVP clínica e TEP mais provável somam 3 cada. Frequência > 100 bpm, imobilização ou cirurgia "
          "e tromboembolismo prévio somam 1,5 por item. Hemoptise e neoplasia somam 1 cada. "
          "Dois níveis de probabilidade pré-teste, com corte em > 4 pontos.",
          "Adultos com suspeita de tromboembolismo pulmonar (TEP), fora da gestação.",
          "No item de trombose venosa profunda (TVP), exigir pelo menos edema de perna e dor à palpação "
          "das veias profundas. O escore isolado não confirma nem exclui TEP.",
          "Wells et al. · PMID 10744147 · NICE NG158, tabela 2",
          "https://www.nice.org.uk/guidance/ng158/resources/venous-thromboembolic-diseases-"
          "diagnosis-management-and-thrombophilia-testing-pdf-66141847001797#page=12", date="2026-12-31"),
    _tool("has_bled", "HAS-BLED · ESC 2020", [
        _AGE, _field("sbp", "Pressão sistólica (mmHg)"),
        _field("renal", "Diálise, transplante renal ou creatinina > 200 µmol/L", _YN),
        _field("liver", "Disfunção hepática pelo critério abaixo", _YN),
        _field("stroke", "AVC prévio", [("0", "Não"), ("1", "Isquêmico"), ("2", "Hemorrágico")]),
        _field("bleeding", "Outra hemorragia maior prévia, anemia ou plaquetopenia grave", _YN),
        _field("inr", "Em antagonista da vitamina K com tempo na faixa terapêutica < 60%", _YN),
        _field("frailty", "Fragilidade extrema", _YN),
        _field("drugs", "Uso de antiagregante ou anti-inflamatório não esteroidal", _YN),
        _field("alcohol", "Consumo excessivo de álcool", _YN)],
          "Um ponto por fator. Hipertensão se sistólica > 160 mmHg. Idade > 65 anos ou fragilidade extrema "
          "somam no máximo 1. Rim e fígado contam separadamente, assim como medicamentos e álcool. "
          "AVC hemorrágico conta em AVC e sangramento, sem duplicar o ponto de sangramento.",
          "Adultos com fibrilação atrial. Exercício de risco hemorrágico pela tabela 10 da ESC 2020.",
          "Fígado com cirrose ou bilirrubina > 2 vezes o limite superior junto de AST, ALT ou fosfatase "
          "alcalina > 3 vezes o respectivo limite. Álcool em excesso com impacto clínico, por exemplo, "
          "> 14 unidades por semana. O total isolado não define anticoagulação.",
          "Pisters et al. · PMID 20299623 · ESC 2020, tabela 10",
          "https://academic.oup.com/eurheartj/article/42/5/373/5899003", date="2026-12-31"),
    _tool("qsofa", "qSOFA", [
        _field("rr", "Frequência respiratória (irpm)"), _field("sbp", "Pressão sistólica (mmHg)"),
        _field("altered", "Alteração do estado mental", _YN)],
          "Um ponto para cada achado. Frequência respiratória ≥ 22 irpm, pressão sistólica ≤ 100 mmHg "
          "e alteração do estado mental. Total de 0 a 3.",
          "Adultos com suspeita de infecção fora da UTI.",
          "Instrumento prognóstico. Não usar isoladamente para triagem, diagnóstico ou exclusão de sepse.",
          "Singer et al. · Sepsis-3, JAMA 2016 · PMID 26903338",
          "https://pubmed.ncbi.nlm.nih.gov/26903338/", date="2026-12-31"),
    _tool("anion_gap", "Ânion gap · sem potássio", [
        _field("na", "Sódio (mmol/L)"), _field("cl", "Cloreto (mmol/L)"),
        _field("hco3", "Bicarbonato (mmol/L)")],
          "Ânion gap = Na⁺ − (Cl⁻ + HCO₃⁻). Use os eletrólitos da mesma amostra de soro.",
          "Exercícios de equilíbrio acidobásico em adultos.",
          "Sem correção por albumina. A hipoalbuminemia pode reduzir o resultado. "
          "O intervalo de referência depende do método do laboratório.",
          "Kraut e Madias · Clin J Am Soc Nephrol, 2007 · PMID 17699401",
          "https://pubmed.ncbi.nlm.nih.gov/17699401/", date="2026-12-31"),
    _tool("pam", "Pressão arterial média", _PRESSURE,
          "PAM estimada = PAD + (PAS − PAD) ÷ 3.", "Adultos em repouso com frequência cardíaca habitual.",
          "A aproximação perde precisão quando varia a duração relativa da sístole e da diástole.",
          *_AHA, date="2027-01-01"),
    _tool("pulso", "Pressão de pulso", _PRESSURE,
          "PP = PAS − PAD.", "Exercício com medidas de pressão arterial em adultos.",
          "Use valores da mesma aferição. A diferença isolada não define diagnóstico.",
          *_AHA, date="2027-01-01"),
    _tool("choque", "Índice de choque", [_RATE, _PRESSURE[0]],
          "Índice de choque = frequência cardíaca ÷ pressão sistólica.",
          "Exercícios de hemodinâmica em adultos.",
          "Depende da idade e de outros fatores. O resultado isolado não confirma nem exclui choque.",
          "Rappaport et al. · Am J Emerg Med, 2013 · PMID 23478110",
          "https://pubmed.ncbi.nlm.nih.gov/23478110/", date="2027-01-01"),
    _tool("debito", "Débito cardíaco", [_RATE, _field("sv", "Volume sistólico (mL por batimento)")],
          "DC em L/min = frequência cardíaca × volume sistólico em mL ÷ 1000.",
          "Exercícios de fisiologia cardiovascular de adultos.",
          "Requer o volume e a frequência do mesmo período. Não estima o volume sistólico.",
          *_CARDIAC, date="2027-01-01"),
    _tool("indice", "Índice cardíaco", [_field("co", "Débito cardíaco (L/min)"), _field("bsa", "Superfície corporal (m²)")],
          "IC = débito cardíaco ÷ superfície corporal.", "Exercícios com adultos.",
          "A indexação depende da superfície informada. Não confundir m² com altura em metros.",
          *_CARDIAC, date="2027-01-01"),
    _tool("cintura", "Relação cintura-estatura", [_field("waist", "Cintura (cm)"), _HEIGHT],
          "Relação = circunferência da cintura ÷ estatura, ambas em centímetros.",
          "Adultos com IMC abaixo de 35 kg/m² segundo a diretriz NG246.",
          "Estimativa de adiposidade central para estudo. Interpretar junto com o IMC.",
          "NICE · NG246, seção 1.9", "https://www.nice.org.uk/guidance/ng246", date="2027-01-01"),
    _tool("unidades", "Conversão de unidades", [
        _field("value", "Valor"), _field("from", "De", _CHOICES), _field("to", "Para", _CHOICES)],
          "Multiplicar por 10 elevado à diferença entre os expoentes dos prefixos de origem e destino.",
          "Exercícios com massa, volume ou comprimento.",
          "Use apenas unidades da mesma grandeza. Não converte concentrações nem calcula doses.",
          "NIST · Prefixos do SI", "https://www.nist.gov/pml/owm/metric-si-prefixes"),
)


def tools():
    """Return independent, JSON-compatible UI descriptions. No preset clinical answers."""
    return deepcopy(list(_TOOLS))


# Input guardrails for the examples, not diagnostic ranges.
_BOUNDS = {"sv": ("1", "350"), "co": ("0.1", "50"), "bsa": ("0.1", "5"), "waist": ("20", "400"),
           "weight": ("10", "600"), "height": ("50", "280"), "cr": ("0.1", "50"),
           "hr": ("1", "400"), "na": ("60", "250"), "cl": ("20", "220"), "hco3": ("0.1", "100"),
           "urea": ("0.1", "200"), "rr": ("1", "150"), "sbp": ("1", "400"), "dbp": ("1", "300")}


def _parse(tool, field, raw):
    key, label = field["id"], field["label"]
    if not isinstance(raw, str) or not 0 < len(raw) <= 24:
        raise ValueError(f"Preencha o campo {label}.")
    if "options" in field:
        if raw not in (value for value, _ in field["options"]):
            raise ValueError(f"Selecione uma opção em {label}.")
        return raw
    value = raw.strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,9})?", value):
        raise ValueError(f"Confira {label}. Use um decimal sem separador de milhar.")
    number = Decimal(value)
    if key in ("age", "rr", "hr", "sbp", "dbp") and number != int(number):
        raise ValueError(f"Use um número inteiro em {label}.")
    if key == "age":
        low, high = (20 if tool == "imc" else 18), (92 if tool == "cockcroft" else 120)
        if not low <= number <= high:
            raise ValueError(f"Exercício disponível de {low} a {high} anos.")
    elif key in _BOUNDS:
        low, high = _BOUNDS[key]
        if not Decimal(low) <= number <= Decimal(high):
            low = low.replace(".", ",")
            raise ValueError(f"Confira {label}. Faixa deste exercício de {low} a {high}.")
    return number


def _fmt(number, digits=None):
    if digits is None:
        return format(number.normalize(), "f").replace(".", ",")
    return format(number, f".{digits}f").replace(".", ",")


def calculate(tool_id, values_dict):
    """Validate a single complete exercise, then return plain text suitable for both clients."""
    tool = next((t for t in _TOOLS if t["id"] == tool_id), None)
    if not tool:
        raise ValueError("Ferramenta desconhecida.")
    if not isinstance(values_dict, dict) or set(values_dict) != {f["id"] for f in tool["fields"]}:
        raise ValueError("Confira os campos deste exercício.")
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 40, ROUND_HALF_UP
        v = {f["id"]: _parse(tool_id, f, values_dict[f["id"]]) for f in tool["fields"]}
        return _result(tool_id, v)


def _result(key, v):
    if key in ("pam", "pulso"):
        delta = v["sbp"] - v["dbp"]
        if delta <= 0:
            raise ValueError("A pressão sistólica precisa superar a diastólica.")
        if key == "pam":
            return f"Pressão arterial média estimada · {_fmt(v['dbp'] + delta / 3, 1)} mmHg"
        return f"Pressão de pulso · {_fmt(delta)} mmHg"
    if key == "choque":
        return f"Índice de choque · {_fmt(v['hr'] / v['sbp'], 2)}"
    if key == "debito":
        return f"Débito cardíaco · {_fmt(v['hr'] * v['sv'] / 1000, 2)} L/min"
    if key == "indice":
        return f"Índice cardíaco · {_fmt(v['co'] / v['bsa'], 2)} L/min/m²"
    if key == "cintura":
        return f"Relação cintura-estatura · {_fmt(v['waist'] / v['height'], 3)}"
    if key == "imc":
        bmi = v["weight"] / (v["height"] / 100) ** 2
        return f"IMC estimado · {_fmt(bmi, 2)} kg/m²"
    if key == "mosteller":
        area = (v["height"] * v["weight"] / 3600).sqrt()
        return f"Superfície corporal estimada · {_fmt(area, 2)} m²"
    if key == "ckd_epi":
        female = v["sex"] == "F"
        k, alpha = (Decimal("0.7"), Decimal("-0.241")) if female else (Decimal("0.9"), Decimal("-0.302"))
        ratio = v["cr"] / k
        estimate = (142 * min(ratio, Decimal(1))**alpha * max(ratio, Decimal(1))**Decimal("-1.2")
                    * Decimal("0.9938")**v["age"])
        if female:
            estimate *= Decimal("1.012")
        return f"TFG estimada · {_fmt(estimate, 1)} mL/min/1,73 m²"
    if key == "cockcroft":
        clearance = (140 - v["age"]) * v["weight"] / (72 * v["cr"])
        if v["sex"] == "F":
            clearance *= Decimal("0.85")
        return f"Depuração estimada de creatinina · {_fmt(clearance, 1)} mL/min"
    if key == "glasgow":
        parts = (v["eye"], v["verbal"], v["motor"])
        detail = f"O{parts[0]} V{parts[1]} M{parts[2]}"
        if "NT" in parts:
            return f"{detail} · Sem total por componente não testável."
        return f"Glasgow · {sum(map(int, parts))}/15 · {detail}"
    if key == "curb65":
        if v["dbp"] >= v["sbp"]:
            raise ValueError("A pressão diastólica precisa ser menor que a sistólica.")
        criteria = (v["confusion"] == "1", v["urea"] > 7, v["rr"] >= 30,
                    v["sbp"] < 90 or v["dbp"] <= 60, v["age"] >= 65)
        return "CURB-65 · {}/5 · C{} U{} R{} B{} 65({})".format(sum(criteria), *map(int, criteria))
    if key == "cha2ds2_vasc":
        years = 2 if v["age"] >= 75 else int(v["age"] >= 65)
        total = (years + (v["sex"] == "F") + 2 * int(v["stroke"])
                 + sum(int(v[f]) for f in ("hf", "htn", "dm", "vascular")))
        return f"CHA₂DS₂-VASc · {total}/9 · {years} por idade e {2 * int(v['stroke'])} por AVC, AIT ou embolia."
    if key == "wells":
        units = (6 * (int(v["dvt"]) + int(v["alternative"]))
                 + 3 * ((v["hr"] > 100) + int(v["immobility"]) + int(v["previous"]))
                 + 2 * (int(v["hemoptysis"]) + int(v["cancer"])))
        score = Decimal(units) / 2
        level = "provável" if score > 4 else "improvável"
        return f"Wells · {_fmt(score)}/12,5 · TEP {level} na classificação de dois níveis."
    if key == "has_bled":
        history = int(v["stroke"] != "0") + int(v["stroke"] == "2" or v["bleeding"] == "1")
        total = (int(v["sbp"] > 160) + history + int(v["age"] > 65 or v["frailty"] == "1")
                 + sum(int(v[k]) for k in ("renal", "liver", "inr", "drugs", "alcohol")))
        return f"HAS-BLED · {total}/9 · ESC 2020"
    if key == "qsofa":
        total = int(v["rr"] >= 22) + int(v["sbp"] <= 100) + int(v["altered"])
        return f"qSOFA · {total}/3 · Escore prognóstico"
    if key == "anion_gap":
        gap = v["na"] - v["cl"] - v["hco3"]
        return f"Ânion gap · {_fmt(gap)} mmol/L · Sem K⁺, sem correção por albumina"
    src, dest = v["from"], v["to"]
    kind, exp = _UNITS[src]
    target, target_exp = _UNITS[dest]
    if target != kind:
        raise ValueError("Escolha duas unidades da mesma grandeza.")
    return f"{_fmt(v['value'])} {src} = {_fmt(v['value'].scaleb(exp-target_exp))} {dest}"
