"""
Synthetic dataset generator

Creates pairs of fictional documents for the same person:
    - a payslip (PDF)
    - a bank statement (PDF)
plus the correct answers (ground truth) and a labels file.

How to use: from the terminal
    python generate_dataset.py --n 40 --seed 42 --out data/dataset_dev
    python generate_dataset.py --n 40 --seed 23 --out data/dataset_test

Needs: pip install reportlab
All names, companies, banks and amounts are invented.
"""

import argparse # to read parameters from the terminal
import csv
import json
import os
import random
from datetime import date # for dates representation

# PDFs creation
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


# ============================================================
# SETTINGS: read from the terminal 
# ============================================================

# to change the setting from the terminal without opening this code
# every add_argument declare a parameter
parser = argparse.ArgumentParser(description="Generate synthetic payslips and bank statements.") # to read parameters
parser.add_argument("--n", type=int, default=40, help="number of payslip + statement pairs") 
parser.add_argument("--seed", type=int, default=42, help="same seed = same dataset")
parser.add_argument("--out", default="data/dataset_dev", help="output folder")
parser.add_argument("--anomaly-rate", type=float, default=0.35, help="share of cases with an anomaly")
args = parser.parse_args() # arguments
# For example, "--n" is the name of the option to write in the terminal. "--" indicates that is facultative

NUMBER_OF_CASES = args.n
SEED = args.seed
OUTPUT_FOLDER = args.out
ANOMALY_RATE = args.anomaly_rate


# ============================================================
# FICTIONAL DATA TO PICK FROM
# ============================================================

FIRST_NAMES = ["Lukas", "Anna", "Felix", "Laura", "Tobias", "Julia",
               "Stefan", "Lena", "Andreas", "Sarah", "David", "Theresa"]
LAST_NAMES = ["Gruber", "Huber", "Bauer", "Wagner", "Pichler", "Moser",
              "Steiner", "Mayer", "Hofer", "Berger", "Fischer", "Weber"]
EMPLOYERS = ["Alpenblick Logistik GmbH", "Donautal Software GmbH",
             "Kaiserwald Bau AG", "Steirerhof Hotels GmbH"]
OTHER_COMPANIES = ["Nordalp Consulting GmbH", "Murtal Services KG"]
BANKS = ["Bank Nordalp AG", "Kaiserwald Bank AG", "Donau Kreditbank AG", "Wiener Kreditbank AG"]
# Each bank always uses the same statement layout
BANK_LAYOUTS = {
    "Bank Nordalp AG": "classic",
    "Kaiserwald Bank AG": "serif",
    "Donau Kreditbank AG": "typewriter",
    "Wiener Kreditbank AG": "modern",
}
SHOPS = ["Alpenmarkt", "Donau Supermarkt", "Bergbaeckerei",
         "Stadtapotheke", "Drogerie Sonne", "Tankstelle Westbahn"]

# Dictionary with anomalies the script can insert
ANOMALY_TYPES = {
    "net_amount_mismatch": "Salary credit differs from the payslip net pay.",
    "payer_mismatch": "Salary credit comes from a company other than the employer.",
    "period_mismatch": "Bank statement covers a different month than the payslip.",
    "missing_field": "A mandatory payslip field is missing.",
    "missing_salary_credit": "No salary credit on the bank statement.",
    "unexplained_bonus": "Salary credit much higher than usual, no special payment on payslip.",
    "iban_mismatch": "Payslip IBAN differs from the bank statement IBAN.",
    "name_mismatch": "Account holder differs from the employee.",
    "balance_inconsistency": "Closing balance does not match opening balance plus transactions.",
    "payslip_arithmetic_error": "Printed gross pay does not match the sum of the earnings lines.",
}


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def make_name(): 
    # return a random full name
    return random.choice(FIRST_NAMES) + " " + random.choice(LAST_NAMES)


def make_iban():
    # return a random austrian-looking IBAN 
    digits = ""
    for _ in range(18):
        digits = digits + str(random.randint(0, 9))
    return "AT" + digits


def format_amount(amount, style):
    # amount written in one of two styles: either  en (1,850.00 EUR) or eu (1.850,00 €)
    text = f"{amount:,.2f}"                    
    if style == "en":
        return text + " EUR"
    text = text.replace(",", "#").replace(".", ",").replace("#", ".")
    return text + " €"                          # gives 1.850,00 €


def format_date(d, style):
    # Two styles: 'en' -> 31 Mar 2026   'eu' -> 31.03.2026
    if style == "en":
        return d.strftime("%d %b %Y")
    return d.strftime("%d.%m.%Y")


def calculate_pay(base_salary, month):
    # Calculate the payslip amounts (not real Austrian law)
    special_payment = 0.0
    special_label = None
    if month == 6:
        special_payment = base_salary
        special_label = "Holiday bonus (14th salary)"
    if month == 11:
        special_payment = base_salary
        special_label = "Christmas bonus (13th salary)"

    gross = base_salary + special_payment
    social_security = round(gross * 0.18, 2)
    income_tax = round((gross - social_security) * 0.20, 2)
    net = round(gross - social_security - income_tax, 2)
    return special_payment, special_label, gross, social_security, income_tax, net


# ============================================================
# CREATION OF CASES
# ============================================================

def create_case(anomaly, special_month):
    # Create the data of one payslip and one bank statement.
    # An anomaly can be inserted or not
    # 'special_month' is True for a June/November case 

    
    year = random.choice([2025, 2026])
    if special_month:
        month = random.choice([6, 11])
    else:
        month = random.choice([1, 2, 3, 4, 5, 7, 8, 9, 10])
    employee = make_name()
    employer = random.choice(EMPLOYERS)
    iban = make_iban()
    base_salary = round(random.uniform(2200, 5200), 2) # we keep 2 numbers after the comma
    special, special_label, gross, ss, tax, net = calculate_pay(base_salary, month)
    pay_day = date(year, month, 13)

    # payslip created as dictionary
    payslip = {
        "employer_name": employer,
        "employee_name": employee,
        "period": f"{year}-{month:02d}",
        "pay_date": pay_day.isoformat(),
        "base_salary": base_salary,
        "special_payment": special,
        "special_payment_label": special_label,
        "gross_pay": gross,
        "social_security": ss,
        "income_tax": tax,
        "net_pay": net,
        "payment_iban": iban,
    }

    # Salary credit
    statement_month = month
    statement_year = year
    credit_amount = net
    credit_payer = employer
    account_holder = employee
    statement_iban = iban
    details = {} # empty dictionary: it fills only if there are anomalies

    # Insert the anomaly 
    if anomaly == "net_amount_mismatch":
        credit_amount = round(net + random.choice([-1, 1]) * random.uniform(40, 400), 2)
        details = {"payslip_net": net, "statement_credit": credit_amount}

    if anomaly == "payer_mismatch":
        credit_payer = random.choice(OTHER_COMPANIES)
        details = {"payslip_employer": employer, "statement_payer": credit_payer}

    if anomaly == "period_mismatch":
        statement_month = month + 1 if month < 12 else 1
        if statement_month == 1:
            statement_year = year + 1
        details = {"payslip_period": payslip["period"],
                   "statement_period": f"{statement_year}-{statement_month:02d}"}

    if anomaly == "unexplained_bonus":
        credit_amount = round(net * 2, 2)
        details = {"payslip_net": net, "statement_credit": credit_amount}

    if anomaly == "iban_mismatch":
        statement_iban = make_iban()
        details = {"payslip_iban": iban, "statement_iban": statement_iban}

    if anomaly == "name_mismatch":
        account_holder = make_name()
        while account_holder == employee:
            account_holder = make_name()
        details = {"payslip_employee": employee, "statement_holder": account_holder}

    if anomaly == "payslip_arithmetic_error":
        payslip["gross_pay"] = gross + 100
        details = {"computed_gross": gross, "printed_gross": payslip["gross_pay"]}

    if anomaly == "missing_field":
        field = random.choice(["period", "net_pay", "employer_name"])
        payslip[field] = None
        details = {"field": field}

    # Bank statement transactions 
    transactions = []
    transactions.append({"date": date(statement_year, statement_month, 3).isoformat(),
                         "description": "Rent", "counterparty": "Hausverwaltung Lindner GmbH",
                         "amount": -round(net * 0.25, 2)}) # rent
    for _ in range(random.randint(10, 22)):
        day = random.randint(1, 28)
        transactions.append({"date": date(statement_year, statement_month, day).isoformat(),
                             "description": "Card payment",
                             "counterparty": random.choice(SHOPS), # random shops payments
                             "amount": -round(random.uniform(2, 157), 2)})

    if anomaly == "missing_salary_credit":
        details = {"payslip_net": net}
    else:
        transactions.append({"date": date(statement_year, statement_month, 13).isoformat(),
                             "description": f"Salary {statement_month:02d}/{statement_year}",
                             "counterparty": credit_payer, # salary 
                             "amount": credit_amount})

    transactions.sort(key=lambda t: t["date"])    # transactions ordered by date

    # Balances
    opening_balance = round(1200 + random.expovariate(1 / 5000), 2) # smaller initial balances are ofter generated
    total = sum(t["amount"] for t in transactions) # sum of transactions
    closing_balance = round(opening_balance + total, 2)
    if anomaly == "balance_inconsistency": # an anomaly can be introduced
        correct_closing = closing_balance
        closing_balance = round(closing_balance + 100, 2)
        details = {"computed_closing": correct_closing, "printed_closing": closing_balance}

    statement = {
        "bank_name": random.choice(BANKS),
        "account_holder": account_holder,
        "iban": statement_iban,
        "period": f"{statement_year}-{statement_month:02d}",
        "opening_balance": opening_balance,
        "closing_balance": closing_balance,
        "transactions": transactions,
    }
    return payslip, statement, details


# ============================================================
# PDFs writing - A function for payslips and one for the bank statements
# ============================================================

STYLES = getSampleStyleSheet()      # Collection of styles "Title", "Normal", "Heading2", "Italic", ...

# Layouts for the bank statement: each bank "prints" its statements differently
LAYOUTS = {
    "classic": {"font": "Helvetica", "bold": "Helvetica-Bold", "color": "#1f4e79",
                "title": "ACCOUNT STATEMENT", "split_amounts": False},
    "serif": {"font": "Times-Roman", "bold": "Times-Bold", "color": "#5a3e1b",
              "title": "Statement of Account", "split_amounts": True},
    "typewriter": {"font": "Courier", "bold": "Courier-Bold", "color": "#333333",
                   "title": "BANK STATEMENT", "split_amounts": False},
    "modern": {"font": "Helvetica", "bold": "Helvetica-Bold", "color": "#1b7f79",
               "title": "Account Activity", "split_amounts": True},
}

def text(content, layout, size=10, bold=False):
    # it writes a paragraph with the font of the chosen layout
    font = layout["bold"] if bold else layout["font"]
    style = ParagraphStyle("custom", fontName=font, fontSize=size, leading=size + 4)
    return Paragraph(content, style)

def make_table(rows, column_widths, header_color, font="Helvetica", bold_font="Helvetica-Bold"):
    # Create a table: the first row is the header (coloured), amounts are aligned right
    table = Table(rows, colWidths=column_widths)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_color),        # header row background
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),         # header row text
        ("FONTNAME", (0, 0), (-1, -1), font),                 # font of the whole table
        ("FONTNAME", (0, 0), (-1, 0), bold_font),             # header row bold
        ("ALIGN", (-1, 0), (-1, -1), "RIGHT"),                # last column (amounts) to the right
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.grey),    # thin line under every row
    ]))
    return table


def write_payslip_pdf(payslip, path, style):
    # Build the payslip as a list of blocks (title, text, tables)
    blocks = []
    blocks.append(Paragraph(payslip["employer_name"] or "", STYLES["Title"]))
    blocks.append(Paragraph("<b>PAYSLIP</b>", STYLES["Heading2"]))

    # Header: employee data
    blocks.append(Paragraph("Employee: " + (payslip["employee_name"] or ""), STYLES["Normal"]))
    blocks.append(Paragraph("Pay period: " + (payslip["period"] or ""), STYLES["Normal"]))
    pay_date = format_date(date.fromisoformat(payslip["pay_date"]), style)
    blocks.append(Paragraph("Payment date: " + pay_date, STYLES["Normal"]))
    blocks.append(Paragraph("Paid to IBAN: " + payslip["payment_iban"], STYLES["Normal"]))
    blocks.append(Spacer(1, 15))                              # empty space

    # Table with the pay items
    rows = [["Description", "Amount"]]
    rows.append(["Base salary", format_amount(payslip["base_salary"], style)])
    if payslip["special_payment"] > 0:
        rows.append([payslip["special_payment_label"], format_amount(payslip["special_payment"], style)])
    rows.append(["Gross pay", format_amount(payslip["gross_pay"], style)])
    rows.append(["Social security", format_amount(-payslip["social_security"], style)])
    rows.append(["Income tax", format_amount(-payslip["income_tax"], style)])
    net_text = "" if payslip["net_pay"] is None else format_amount(payslip["net_pay"], style)
    rows.append(["NET PAY", net_text])

    table = make_table(rows, [300, 150], colors.HexColor("#1f4e79"))
    table.setStyle(TableStyle([("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold")]))  # last row bold
    blocks.append(table)

    blocks.append(Spacer(1, 30))
    blocks.append(Paragraph("SYNTHETIC TEST DATA - all names, companies and accounts are fictional.",
                            STYLES["Italic"]))
    SimpleDocTemplate(path, pagesize=A4).build(blocks) # save table


def write_statement_pdf(statement, path, style, layout_name):
    # build the bank statement with the chosen visual layout
    layout = LAYOUTS[layout_name]
    blocks = []
    blocks.append(text(statement["bank_name"], layout, size=18, bold=True))
    blocks.append(Spacer(1, 6))
    blocks.append(text(layout["title"], layout, size=13, bold=True))
    blocks.append(Spacer(1, 8))
    blocks.append(text("Account holder: " + statement["account_holder"], layout))
    blocks.append(text("IBAN: " + statement["iban"], layout))
    blocks.append(text("Statement period: " + statement["period"], layout))
    blocks.append(text("Opening balance: " + format_amount(statement["opening_balance"], style), layout))
    blocks.append(Spacer(1, 15))

    if layout["split_amounts"]:
        # Two amount columns: money out (Debit) and money in (Credit), both written without sign
        rows = [["Date", "Description", "Counterparty", "Debit", "Credit"]]
        for t in statement["transactions"]:
            debit = format_amount(-t["amount"], style) if t["amount"] < 0 else ""
            credit = format_amount(t["amount"], style) if t["amount"] > 0 else ""
            rows.append([format_date(date.fromisoformat(t["date"]), style),
                         t["description"], t["counterparty"], debit, credit])
        widths = [70, 95, 150, 72, 72]
    else:
        # One amount column: money out has a minus sign
        rows = [["Date", "Description", "Counterparty", "Amount"]]
        for t in statement["transactions"]:
            rows.append([format_date(date.fromisoformat(t["date"]), style),
                         t["description"], t["counterparty"],
                         format_amount(t["amount"], style)])
        widths = [75, 110, 170, 100]

    table = make_table(rows, widths, colors.HexColor(layout["color"]), layout["font"], layout["bold"])
    if layout["split_amounts"]:
        table.setStyle(TableStyle([("ALIGN", (-2, 0), (-1, -1), "RIGHT")]))  # also Debit column to the right
    blocks.append(table)

    blocks.append(Spacer(1, 12))
    blocks.append(text("Closing balance: " + format_amount(statement["closing_balance"], style),
                       layout, size=11, bold=True))
    blocks.append(Spacer(1, 30))
    blocks.append(text("SYNTHETIC TEST DATA - all names, companies and accounts are fictional.", layout, size=8))
    SimpleDocTemplate(path, pagesize=A4).build(blocks) # save table


# ============================================================
# MAIN PROGRAM
# ============================================================

random.seed(SEED)
anomaly_names = list(ANOMALY_TYPES.keys())
anomaly_counter = 0
labels = []

# Choose numbers and types of anomalies: random, but at least 9
maximum = round(NUMBER_OF_CASES * ANOMALY_RATE)       
minimum = min(9, maximum)
number_with_anomaly = random.randint(minimum, maximum)
cases_with_anomaly = random.sample(range(1, NUMBER_OF_CASES + 1), number_with_anomaly)

for i in range(1, NUMBER_OF_CASES + 1):
    case_id = f"case_{i:03d}"

    # Decide what kind of case is
    anomaly = None
    special_month = False
    if i in cases_with_anomaly:
        # take the anomalies in turn, so every type appears
        anomaly = anomaly_names[anomaly_counter % len(anomaly_names)]
        anomaly_counter = anomaly_counter + 1
    elif random.random() < 0.2:
        special_month = True          # legitimate June/November bonus

    payslip, statement, details = create_case(anomaly, special_month)

    # Create the folder and the files of this case
    folder = os.path.join(OUTPUT_FOLDER, "cases", case_id)
    os.makedirs(folder, exist_ok=True) # here styles are chosen
    payslip_style = random.choice(["en", "eu"])
    statement_style = random.choice(["en", "eu"])
    write_payslip_pdf(payslip, os.path.join(folder, "payslip.pdf"), payslip_style)
    layout_name = BANK_LAYOUTS[statement["bank_name"]]
    write_statement_pdf(statement, os.path.join(folder, "bank_statement.pdf"), statement_style, layout_name)

    # Save the correct answers
    salary_credit = None
    for t in statement["transactions"]:
        if t["description"].startswith("Salary"):
            salary_credit = t

    # correct answers
    ground_truth = {
        "case_id": case_id,
        "payslip": payslip,
        "bank_statement": statement,
        "salary_credit": salary_credit,
        "anomalies": [],
        "edge_case": "legit_special_payment" if special_month else None,
         "payslip_style": payslip_style,
        "statement_style": statement_style, 
        "statement_layout": layout_name,
    }
    if anomaly is not None:
        ground_truth["anomalies"].append({"type": anomaly,
                                          "description": ANOMALY_TYPES[anomaly],
                                          "details": details})

    with open(os.path.join(folder, "ground_truth.json"), "w", encoding="utf-8") as f: # build the path of the file
        json.dump(ground_truth, f, indent=2, ensure_ascii=False) # to transform the text in json

    labels.append({"case_id": case_id,
                   "has_anomaly": anomaly is not None,
                   "anomaly_type": anomaly or "",
                   "edge_case": "legit_special_payment" if special_month else "",
                   "payslip_style": payslip_style,
                   "statement_style": statement_style, 
                   "statement_layout": layout_name})

# Save the labels file to have a sum up of all the dataset as a unique table
with open(os.path.join(OUTPUT_FOLDER, "labels.csv"), "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["case_id", "has_anomaly", "anomaly_type",
                                           "edge_case", "payslip_style", "statement_style", "statement_layout"])
    writer.writeheader()
    writer.writerows(labels)

with_anomaly = sum(1 for row in labels if row["has_anomaly"])
print(f"Done: {len(labels)} cases in {OUTPUT_FOLDER}, {with_anomaly} with an anomaly.")
