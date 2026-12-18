from retrieval import retrieve, load_rules

q = "biển dừng đậu xe thì đậu xe trước biển hay sau biển"
print("Top 6:")
for r in retrieve(q, limit=6):
    print(" ", r["article"], r["clause"], "trang", r["pdf_page"])
print("Đoạn chứa câu 'hiệu lực bắt đầu từ vị trí đặt biển':")
for r in load_rules():
    if "bắt đầu từ vị trí đặt biển" in " ".join(r["text"].split()):
        print(" ", r["article"], r["clause"], "trang", r["pdf_page"])