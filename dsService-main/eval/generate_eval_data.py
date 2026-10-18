import json
import random

# Ground truth generator for 220 realistic synthetic financial messages
# (HDFC, SBI, ICICI, Axis, Kotak, PNB, Bank of Baroda, IndusInd, UPI/GPay/PhonePe,
#  Conversational inputs, and Non-financial/Negative edge cases like OTPs & balance alerts)

banks = ["HDFC", "SBI", "ICICI", "AXIS", "KOTAK", "PNB", "BOB"]
merchants = [
    ("Swiggy", "Food & Dining"),
    ("Zomato", "Food & Dining"),
    ("Uber", "Transportation"),
    ("Ola", "Transportation"),
    ("Amazon", "Shopping"),
    ("Flipkart", "Shopping"),
    ("Starbucks", "Food & Dining"),
    ("Blinkit", "Groceries"),
    ("Zepto", "Groceries"),
    ("Reliance Fresh", "Groceries"),
    ("Shell Petrol", "Fuel"),
    ("BookMyShow", "Entertainment"),
    ("Netflix", "Entertainment"),
    ("Apollo Pharmacy", "Healthcare"),
    ("Decathlon", "Sports")
]

dataset = []

# 1. Standard Bank Debit Card / Credit Card SMS (75 samples)
card_templates = [
    "Alert: Rs.{amount} debited from {bank} Bank card XX{acct} at {merchant} on {date}. Avail Bal: INR {bal}.",
    "Your {bank} credit card ending {acct} was spent for Rs {amount} at {merchant}. Avl limit: Rs {bal}.",
    "INR {amount} spent on your {bank} Card {acct} at {merchant} on {date}. Bal: {bal}.",
    "{bank} Bank: Transaction of INR {amount} successful on card XX{acct} at {merchant}.",
    "Transaction alert: Rs.{amount} spent on {bank} Debit Card ending {acct} at {merchant}."
]

for i in range(75):
    m_name, m_cat = random.choice(merchants)
    b_name = random.choice(banks)
    amt = round(random.uniform(50.0, 7500.0), 2)
    acct = str(random.randint(1000, 9999))
    bal = round(random.uniform(10000.0, 85000.0), 2)
    template = random.choice(card_templates)
    text = template.format(amount=amt, bank=b_name, acct=acct, merchant=m_name, date="18-Oct-26", bal=bal)
    dataset.append({
        "id": f"card_{i+1}",
        "raw_text": text,
        "is_transaction": True,
        "expected": {
            "amount": amt,
            "currency": "INR",
            "merchant": m_name,
            "category": m_cat,
            "transaction_type": "DEBIT",
            "payment_mode": "CARD",
            "account_ref": f"XX{acct}",
            "bank_name": b_name
        }
    })

# 2. UPI / VPA Transactions (75 samples)
upi_templates = [
    "Sent Rs.{amount} from {bank} Bank A/c XX{acct} to {merchant} via UPI ref {ref}. Avail Bal Rs.{bal}.",
    "Paid INR {amount} to {merchant} ({vpa}) using UPI on {date} from {bank} A/c XX{acct}.",
    "Your A/c {acct} debited by INR {amount} towards UPI payment to {merchant}. Info: UPI/{ref}.",
    "UPI payment of Rs {amount} to {merchant} successful from {bank} account ending {acct}.",
    "Money transferred: Rs.{amount} debited from A/C {acct} to VPA {merchant}@upi."
]

for i in range(75):
    m_name, m_cat = random.choice(merchants)
    b_name = random.choice(banks)
    amt = round(random.uniform(20.0, 3000.0), 2)
    acct = str(random.randint(1000, 9999))
    bal = round(random.uniform(5000.0, 50000.0), 2)
    ref = str(random.randint(100000000000, 999999999999))
    vpa = f"{m_name.lower().replace(' ', '')}@ok{b_name.lower()}"
    template = random.choice(upi_templates)
    text = template.format(amount=amt, bank=b_name, acct=acct, merchant=m_name, vpa=vpa, date="18-Oct", bal=bal, ref=ref)
    dataset.append({
        "id": f"upi_{i+1}",
        "raw_text": text,
        "is_transaction": True,
        "expected": {
            "amount": amt,
            "currency": "INR",
            "merchant": m_name,
            "category": m_cat,
            "transaction_type": "DEBIT",
            "payment_mode": "UPI",
            "account_ref": f"XX{acct}",
            "bank_name": b_name
        }
    })

# 3. Conversational / Casual user free-text inputs (40 samples)
conversational = [
    ("Paid 120 rs for coffee at Starbucks", 120.0, "Starbucks", "Food & Dining", "CASH"),
    ("spent 450 on swiggy for dinner", 450.0, "Swiggy", "Food & Dining", "OTHER"),
    ("took an uber ride for 280 rupees", 280.0, "Uber", "Transportation", "OTHER"),
    ("bought groceries at Blinkit for 850 inr", 850.0, "Blinkit", "Groceries", "OTHER"),
    ("paid 1200 at Shell Petrol pump", 1200.0, "Shell Petrol", "Fuel", "OTHER"),
    ("ordered movie tickets on BookMyShow for 600", 600.0, "BookMyShow", "Entertainment", "OTHER"),
    ("medicines from Apollo Pharmacy cost 340 rs", 340.0, "Apollo Pharmacy", "Healthcare", "OTHER"),
    ("spent 1500 on shoes at Decathlon", 1500.0, "Decathlon", "Sports", "OTHER"),
    ("paid 50 rs to Ramesh for chai", 50.0, "Ramesh", "Food & Dining", "CASH"),
    ("auto fare 180 rs cash", 180.0, "Auto", "Transportation", "CASH"),
]

for i in range(40):
    item = conversational[i % len(conversational)]
    variation_amt = item[1] + (i * 10)
    text = item[0].replace(str(int(item[1])), str(int(variation_amt)))
    dataset.append({
        "id": f"chat_{i+1}",
        "raw_text": text,
        "is_transaction": True,
        "expected": {
            "amount": float(variation_amt),
            "currency": "INR",
            "merchant": item[2],
            "category": item[3],
            "transaction_type": "DEBIT",
            "payment_mode": item[4],
            "account_ref": None,
            "bank_name": None
        }
    })

# 4. Non-Financial / Negatives (OTPs, Promotions, Balance Inquiries) (30 samples)
negatives = [
    "Your OTP for HDFC NetBanking login is 849201. Do not share with anyone.",
    "SBI: Your One Time Password (OTP) for transaction of INR 500 is 192842.",
    "Dear Customer, your ICICI Bank account balance for A/C XX8812 is INR 45,210.50.",
    "Congratulations! You are pre-approved for a personal loan of Rs 5,00,000 from Axis Bank.",
    "Reminder: Your credit card bill of Rs 12,450 is due on 25-Oct. Pay now to avoid late fees.",
    "Download the new Kotak 811 app and win cashback up to Rs 500 on your first bill payment.",
    "Your security verification code is 449210. Valid for 10 minutes.",
    "Dear user, keep your account safe by never sharing password or CVV.",
    "Exclusive offer: Get flat 20% off on your next dining visit using your card.",
    "Your request for cheque book dispatch has been successfully received."
]

for i in range(30):
    text = negatives[i % len(negatives)]
    dataset.append({
        "id": f"neg_{i+1}",
        "raw_text": text,
        "is_transaction": False,
        "expected": None
    })

with open("dsService-main/eval/eval_dataset.json", "w", encoding="utf-8") as f:
    json.dump(dataset, f, indent=2)

print(f"Generated {len(dataset)} evaluation samples in dsService-main/eval/eval_dataset.json")
