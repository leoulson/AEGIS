"""Educational calculations shared by the native and PC views. No patient storage."""
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP, localcontext
import re


def _field(key, label, options=None):
    entry = dict(id=key, label=label)
    if options:
        entry["options"] = [list(pair) for pair in options]
    return entry


def _tool(key, title, fields, formula, population, limits, source, url):
    return dict(id=key, title=title, fields=fields, formula=formula, population=population,
                limits=limits, source=source, url=url, date="2026-12-29")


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
_BOUNDS = {"weight": ("10", "600"), "height": ("50", "280"), "cr": ("0.1", "50"),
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
    if key in ("age", "rr", "sbp", "dbp") and number != int(number):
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
    src, dest = v["from"], v["to"]
    kind, exp = _UNITS[src]
    target, target_exp = _UNITS[dest]
    if target != kind:
        raise ValueError("Escolha duas unidades da mesma grandeza.")
    return f"{_fmt(v['value'])} {src} = {_fmt(v['value'].scaleb(exp-target_exp))} {dest}"
