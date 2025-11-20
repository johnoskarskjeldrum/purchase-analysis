import pdfplumber
import re
import json
import os
from datetime import datetime

class ReceiptParser:
    def __init__(self):
        pass

    def parse_pdf(self, path):
        with pdfplumber.open(path) as pdf:
            text = ""
            for page in pdf.pages:
                text += page.extract_text() + "\n"
        
        return self.parse_text(text)

    def parse_text(self, text):
        lines = text.split('\n')
        data = {
            "store": "",
            "date": None,
            "items": [],
            "total": 0.0
        }

        # Extract Store (First line usually)
        if lines:
            data["store"] = lines[0].strip()

        # State flags
        in_items_section = False
        
        ignore_keywords = ["Rabatt", "Totalt", "Bank", "Herav", "MVA", "Sum", "Utbytte", "Medlemsfordeler", "Ordinært", "SalgskKvittering", "Butikk", "Telefon", "Org.nr", "Terminal", "Clerk", "AID", "MASTERCARD", "Visa", "BankAxept", "Kjøp", "Totalbeløp", "Godkjent", "Authorization", "Spart", "Andre rabatter", "Medlemsnr", "Takk for", "medlemsrabatt", "Miljømerket"]
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if not line:
                i += 1
                continue

            # Look for Date to start items section
            # Pattern: DD.MM.YYYY HH:MM
            if not data["date"]:
                date_match = re.search(r'(\d{2}\.\d{2}\.\d{4})\s+(\d{2}:\d{2})', line)
                if date_match:
                    data["date"] = f"{date_match.group(1)} {date_match.group(2)}"
                    in_items_section = True
                    i += 1
                    continue

            # Check for Total to end items section
            if line.startswith("Totalt"):
                in_items_section = False
                # Extract price at the end
                parts = line.split()
                try:
                    data["total"] = float(parts[-1].replace(',', '.'))
                except ValueError:
                    pass
                i += 1
                continue

            if in_items_section:
                # Check for Item
                # Heuristic: Ends with a number, doesn't contain ignore keywords
                if any(keyword.lower() in line.lower() for keyword in ignore_keywords):
                    i += 1
                    continue

                # Check if line ends with a price-like number
                # Regex for price at end of line: \d+\.\d{2}$
                price_match = re.search(r'(\d+\.\d{2})$', line)
                if price_match:
                    price = float(price_match.group(1))
                    name = line[:price_match.start()].strip()
                    
                    item = {
                        "name": name,
                        "price": price,
                        "quantity": None,
                        "unit": None,
                        "unit_price": None
                    }
                    
                    # Peek at next line for quantity/unit price
                    if i + 1 < len(lines):
                        next_line = lines[i+1].strip()
                        
                        # Pattern 1: Weight - "0.394 kg 22.90 kr/kg"
                        weight_match = re.search(r'^(\d+\.\d+)\s+kg\s+(\d+\.\d+)\s+kr/kg', next_line)
                        if weight_match:
                            item["quantity"] = float(weight_match.group(1))
                            item["unit"] = "kg"
                            item["unit_price"] = float(weight_match.group(2))
                            i += 1 # Skip next line as it's consumed
                        
                        # Pattern 2: Count - "Antall: 2 stk 51.90 kr/stk"
                        else:
                            count_match = re.search(r'^Antall:\s+(\d+)\s+stk\s+(\d+\.\d+)\s+kr/stk', next_line)
                            if count_match:
                                item["quantity"] = float(count_match.group(1))
                                item["unit"] = "stk"
                                item["unit_price"] = float(count_match.group(2))
                                i += 1 # Skip next line as it's consumed

                    data["items"].append(item)
            
            i += 1

        return data

def main():
    directory = "receipts"
    output_dir = "output"
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    receipts = []
    
    for filename in os.listdir(directory):
        if filename.endswith(".pdf"):
            print(f"Processing {filename}...")
            parser = ReceiptParser()
            try:
                data = parser.parse_pdf(os.path.join(directory, filename))
                data["filename"] = filename
                receipts.append(data)
                
                # Save individual JSON
                json_filename = os.path.splitext(filename)[0] + ".json"
                output_path = os.path.join(output_dir, json_filename)
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                print(f"Saved to {output_path}")
                
            except Exception as e:
                print(f"Error processing {filename}: {e}")

    # Optional: still print summary or all data if needed, but for now just indicate completion
    print(f"Processed {len(receipts)} receipts.")

if __name__ == "__main__":
    main()
