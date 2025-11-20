import pdfplumber

def inspect_pdf(path):
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            print("--- Page Text ---")
            print(text)
            print("-----------------")

if __name__ == "__main__":
    inspect_pdf("coop-1312704-8-555969.pdf")
