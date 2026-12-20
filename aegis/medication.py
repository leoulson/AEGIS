"""Offline arithmetic for GTK. Parity tests use the original medication-core.js."""
from decimal import Decimal, localcontext
import re

UNITS = {"mg-kg-dose": "mg/kg/dose", "mg-kg-day": "mg/kg/dia",
         "mg-dose": "mg/dose", "mg-day": "mg/dia"}
DRUGS = {"paracetamol": "Paracetamol", "ibuprofen": "Ibuprofeno", "cetirizine": "Cetirizina"}


def number(raw, field, allow_zero=False):
    text = str(raw).strip().replace(",", ".")
    if not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)", text) or len(text) > 16:
        raise ValueError(f"Confira {field}. Use apenas números e uma vírgula decimal.")
    value = Decimal(text)
    if not allow_zero and not value:
        raise ValueError(f"Confira {field}. O valor precisa ser positivo.")
    return value


def fmt(value):
    if not Decimal("0.000001") <= value < Decimal("1e16"):
        raise ValueError("Resultado fora da precisão de exibição. Confira os dados.")
    return f"{value:.6f}".rstrip("0").rstrip(".").replace(".", ",")


def reference(drug, age, weight, choice, freq, special, reviewed):
    if special or not reviewed:
        raise ValueError("Confira as precauções. Condições especiais exigem avaliação individual.")
    if drug == "cetirizine":
        if age < 24:
            raise ValueError("Idade fora do escopo da referência.")
        dose = Decimal("2.5") if age < 72 else Decimal(5 if age < 144 else 10)
        times = 2 if age < 144 else 1
        return dose, "mg-dose", times, dose, dose * times
    if freq not in (3, 4):
        raise ValueError("Frequência fora do escopo da referência.")
    if drug == "paracetamol":
        if age < 1 or (age >= 216 and weight < 50):
            raise ValueError("Idade ou peso fora do escopo da referência.")
        if age >= 216:
            return 1000, "mg-dose", freq, 1000, 4000
        return 15, "mg-kg-dose", freq, 1000, min(60 * weight, 4000)
    if drug == "ibuprofen":
        if age <= 3:
            raise ValueError("Idade fora do escopo da referência.")
        older = age >= 144
        dose = number(choice, "dose selecionada")
        if dose not in ((200, 400) if older else (5, 10)):
            raise ValueError("Confira a dose para a idade.")
        if older:
            return dose, "mg-dose", freq, 400, 1200
        return dose, "mg-kg-dose", freq, 400, min(30 * weight, 1200)
    raise ValueError("Medicamento desconhecido.")


def calculate(*, age, adult, weight, frequency, dose="", unit="", strength="", volume="",
              drug="", choice="", special=False, reviewed=False):
    """Age in months. Reject an invalid regimen rather than reducing it."""
    with localcontext() as ctx:
        ctx.prec = 64
        months = number(age, "idade em meses", True)
        kg = number(weight, "peso em kg")
        if months > 1440 or (months >= 216) != adult:
            raise ValueError("Confira idade em meses e faixa etária.")
        freq = 1 if drug == "cetirizine" else number(frequency, "tomadas em 24 h")
        if freq not in range(1, 25):
            raise ValueError("Informe de 1 a 24 tomadas inteiras.")
        if drug:
            dose, unit, freq, single, day = reference(drug, months, kg, choice, freq, special, reviewed)
        else:
            dose = number(dose, "dose prescrita")
        if unit not in UNITS:
            raise ValueError("Escolha a unidade.")
        amount = Decimal(dose) * (kg if unit.startswith("mg-kg") else 1)
        daily = amount if unit.endswith("-day") else amount * freq
        mg = daily / freq
        if drug and (mg > single or daily > day):
            raise ValueError("Limite da referência excedido. Revise a prescrição. Nenhum ajuste foi feito.")
        result = [f"{fmt(mg)} mg por tomada", f"{fmt(daily)} mg em 24 h", f"{freq} tomada(s) em 24 h"]
        if strength.strip() or volume.strip():
            concentration = number(strength, "quantidade em mg") / number(volume, "volume em mL")
            result += [f"{fmt(mg / concentration)} mL por tomada · {fmt(concentration)} mg/mL",
                       "Confira a graduação da seringa. Não há ajuste ao dispositivo."]
        if drug:
            result += [f"Limites do cadastro · {fmt(single)} mg/dose e {fmt(day)} mg/24 h."]
        else:
            result += ["Somente aritmética. Limites clínicos não verificados."]
        return "\n".join(result)


# Mirror of medication-sources.js, checked against the JS catalog in CI.
SOURCES = {
    "paracetamol": {
        "name": "MSF — Essential drugs",
        "url": "https://medicalguidelines.msf.org/en/viewport/EssDr/english/paracetamol-acetaminophen-oral-16684400.html",
        "updated": "Outubro de 2024",
        "dateKind": "Última atualização declarada",
        "consulted": "2026-11-03",
        "indication": "Dor leve ou febre; via oral",
        "summary": "A partir de 1 mês: 15 mg/kg por dose, 3–4 tomadas/dia; máximo 60 mg/kg/dia. Adultos: 1.000 mg por dose, 3–4 tomadas/dia; máximo 4.000 mg/dia.",
        "cautions": "Hepatopatia, desnutrição aguda grave e dengue com sinais de alarme exigem avaliação e esquemas específicos. Somar paracetamol de todos os produtos. Superdose pode causar lesão hepática grave."
    },
    "ibuprofen": {
        "name": "MSF — Essential drugs",
        "url": "https://medicalguidelines.msf.org/en/viewport/EssDr/english/ibuprofen-oral-16683877.html",
        "updated": None,
        "dateKind": "Atualização da monografia",
        "consulted": "2026-11-03",
        "indication": "Dor leve a moderada ou febre; via oral (exclui doenças reumáticas)",
        "summary": "Crianças acima de 3 meses e menores de 12 anos: 5–10 mg/kg por dose, 3–4 tomadas/dia; máximo 30 mg/kg/dia. A partir de 12 anos: 200–400 mg por dose, 3–4 tomadas/dia; máximo 1.200 mg/dia.",
        "cautions": "Não usar em alergia a AINE, úlcera, sangramento, distúrbio de coagulação, insuficiência renal/hepática grave, insuficiência cardíaca grave, desnutrição, desidratação/hipovolemia ou infecção grave. Evitar na gestação; contraindicado a partir do 6º mês. Interações relevantes: anticoagulantes, metotrexato, outros AINE, diuréticos e IECA. Cautela em idosos e asmáticos."
    },
    "cetirizine": {
        "name": "NHS — Medicines",
        "url": "https://www.nhs.uk/medicines/cetirizine/how-and-when-to-take-cetirizine/",
        "updated": "18/02/2025",
        "dateKind": "Última revisão declarada",
        "consulted": "2026-11-03",
        "indication": "Sintomas alérgicos, como rinite e urticária; via oral",
        "summary": "De 2 a menos de 6 anos: 2,5 mg duas vezes/dia. De 6 a menos de 12 anos: 5 mg duas vezes/dia. A partir de 12 anos: 10 mg uma vez/dia.",
        "cautions": "Doença renal pode exigir redução da dose. Menores de 2 anos ficam fora deste módulo. Alergia ao medicamento e condições especiais exigem avaliação. A frequência pediátrica segue especificamente o NHS; não combinar esquemas de fontes diferentes."
    }
}
