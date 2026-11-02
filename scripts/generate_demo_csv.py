"""Generate the small, entirely fictional Alya Skin demo catalogue."""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "demo"
OUT.mkdir(parents=True, exist_ok=True)

categories = [
    ("cat_cleanser", "Nettoyants et toniques"),
    ("cat_serums", "Sérums et essences"),
    ("cat_moisturizers", "Hydratants et crèmes"),
    ("cat_solar", "Solaire"),
    ("cat_body", "Corps et mains"),
    ("cat_hair", "Cheveux"),
    ("cat_sets", "Coffrets"),
]
suppliers = [
    ("supplier_kbeauty", "Import K-beauty", "KR"),
    ("supplier_japan", "Import japonais", "JP"),
    ("supplier_europe", "Distributeur européen", "FR"),
    ("supplier_morocco", "Cosmétiques marocains", "MA"),
    ("supplier_backup", "Fournisseur pharmaceutique de secours", "MA"),
]
products = [
    ("COSRX Low pH Good Morning Gel Cleanser", "Corée", "cat_cleanser", 155, 96, 18),
    ("COSRX Advanced Snail 96 Mucin Essence", "Corée", "cat_serums", 220, 138, 18),
    ("Beauty of Joseon Glow Serum", "Corée", "cat_serums", 195, 121, 18),
    ("Beauty of Joseon Relief Sun", "Corée", "cat_solar", 185, 115, 18),
    ("Anua Heartleaf 77 Soothing Toner", "Corée", "cat_cleanser", 245, 154, 18),
    ("Laneige Water Sleeping Mask", "Corée", "cat_moisturizers", 315, 201, 18),
    ("Dr.Jart+ Ceramidin Cream", "Corée", "cat_moisturizers", 365, 234, 18),
    ("Skin1004 Madagascar Centella Ampoule", "Corée", "cat_serums", 235, 149, 18),
    ("Isntree Hyaluronic Acid Toner", "Corée", "cat_cleanser", 205, 128, 18),
    ("Some By Mi AHA BHA PHA Miracle Serum", "Corée", "cat_serums", 215, 133, 18),
    ("Round Lab Birch Juice Moisturizing Cream", "Corée", "cat_moisturizers", 285, 181, 18),
    ("La Roche-Posay Cicaplast Baume B5+", "France", "cat_moisturizers", 145, 91, 8),
    ("La Roche-Posay Effaclar Purifying Gel", "France", "cat_cleanser", 135, 84, 8),
    ("Bioderma Sensibio H2O", "France", "cat_cleanser", 125, 77, 8),
    ("Bioderma Atoderm Intensive Baume", "France", "cat_moisturizers", 195, 123, 8),
    ("Avène Cicalfate+ Restorative Cream", "France", "cat_moisturizers", 155, 97, 8),
    ("Avène Cleanance Cleansing Gel", "France", "cat_cleanser", 145, 89, 8),
    ("Vichy Minéral 89 Hyaluronic Serum", "France", "cat_serums", 325, 208, 8),
    ("Vichy Capital Soleil UV-Age Daily", "France", "cat_solar", 285, 181, 8),
    ("NUXE Huile Prodigieuse", "France", "cat_body", 265, 168, 8),
    ("Uriage Eau Thermale Water Cream", "France", "cat_moisturizers", 185, 116, 8),
    ("Uriage Bariéderm Cica-Cream", "France", "cat_moisturizers", 165, 103, 8),
    ("Atlas Naturel Huile d'Argan", "Maroc", "cat_body", 120, 72, 5),
    ("Atlas Naturel Poudre de Ghassoul", "Maroc", "cat_body", 55, 30, 5),
    ("Atlas Naturel Savon Noir à l'Eucalyptus", "Maroc", "cat_body", 45, 24, 5),
    ("Atlas Naturel Eau de Rose", "Maroc", "cat_cleanser", 50, 27, 5),
    ("Atlas Naturel Shampooing à l'Argan", "Maroc", "cat_hair", 75, 42, 5),
    ("Atlas Naturel Crème Mains à l'Argan", "Maroc", "cat_body", 65, 36, 5),
    ("Atlas Naturel Coffret Rituel Hammam", "Maroc", "cat_sets", 190, 112, 5),
    ("Hada Labo Gokujyun Lotion Hydratante", "Japon", "cat_serums", 175, 105, 14),
    ("Biore UV Aqua Rich Watery Essence", "Japon", "cat_solar", 165, 98, 14),
    ("Anessa Perfect UV Milk", "Japon", "cat_solar", 295, 186, 14),
    ("Eucerin UreaRepair Plus Lotion", "Europe", "cat_body", 185, 112, 10),
    ("Weleda Skin Food Original", "Europe", "cat_moisturizers", 145, 86, 10),
    ("ISDIN Fusion Water SPF 50", "Europe", "cat_solar", 255, 158, 10),
    ("CeraVe Moisturizing Cream", "États-Unis", "cat_moisturizers", 155, 92, 16),
    ("CeraVe Foaming Facial Cleanser", "États-Unis", "cat_cleanser", 145, 86, 16),
    ("Alya Skin Gel nettoyant doux de démonstration", "Maroc", "cat_cleanser", 89, 44, 5),
    ("Alya Skin Eau tonique florale de démonstration", "Maroc", "cat_cleanser", 79, 38, 5),
    ("Alya Skin Sérum hydratant de démonstration", "Maroc", "cat_serums", 139, 70, 5),
    ("Alya Skin Sérum éclat de démonstration", "Maroc", "cat_serums", 159, 81, 5),
    ("Alya Skin Crème visage légère de démonstration", "Maroc", "cat_moisturizers", 119, 60, 5),
    ("Alya Skin Crème visage confort de démonstration", "Maroc", "cat_moisturizers", 149, 76, 5),
    ("Alya Skin Baume corps nourrissant de démonstration", "Maroc", "cat_body", 129, 65, 5),
    ("Alya Skin Lotion corps quotidienne de démonstration", "Maroc", "cat_body", 99, 50, 5),
    ("Alya Skin Crème mains de démonstration", "Maroc", "cat_body", 49, 24, 5),
    ("Alya Skin Protection solaire de démonstration SPF 50", "Maroc", "cat_solar", 169, 86, 5),
    ("Alya Skin Shampooing doux de démonstration", "Maroc", "cat_hair", 89, 45, 5),
    ("Alya Skin Coffret découverte de démonstration", "Maroc", "cat_sets", 229, 116, 5),
]
vendors_by_origin = {
    "Corée": "supplier_kbeauty",
    "France": "supplier_europe",
    "Maroc": "supplier_morocco",
    "Japon": "supplier_japan",
    "Europe": "supplier_europe",
    "États-Unis": "supplier_backup",
}
backup_codes = {
    "ALY-001", "ALY-002", "ALY-003", "ALY-004",
    "ALY-012", "ALY-013", "ALY-014", "ALY-015",
    "ALY-018", "ALY-019", "ALY-030", "ALY-031",
    "ALY-032", "ALY-033", "ALY-035", "ALY-036",
}
low_stock = {
    "ALY-006": 5,
    "ALY-007": 4,
    "ALY-008": 6,
    "ALY-032": 5,
}

def write_csv(filename, fieldnames, rows):
    with (OUT / filename).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

write_csv("categories.csv", ["id", "name"], [
    {"id": external_id, "name": name} for external_id, name in categories
])

supplier_rows = [
    ("supplier_kbeauty", "Import K-beauty", "KR", "Fès", "contact@kbeauty.example.invalid"),
    ("supplier_japan", "Import japonais", "JP", "Casablanca", "contact@japan.example.invalid"),
    ("supplier_europe", "Distributeur européen", "FR", "Rabat", "contact@europe.example.invalid"),
    ("supplier_morocco", "Cosmétiques marocains", "MA", "Fès", "contact@maroc.example.invalid"),
    ("supplier_backup", "Fournisseur pharmaceutique de secours", "MA", "Casablanca", "contact@backup.example.invalid"),
]
write_csv("suppliers.csv", ["id", "name", "country_code", "city", "email"], [
    {"id": row[0], "name": row[1], "country_code": row[2], "city": row[3], "email": row[4]}
    for row in supplier_rows
])

customers = []
for i in range(1, 16):
    customers.append({
        "id": f"customer_pro_{i:02d}",
        "name": [
            "Pharmacie Al Amal", "Parapharmacie Medina", "Institut Zayna", "Spa Atlas",
            "Pharmacie Bab Boujloud", "Parapharmacie Nour", "Institut Safa", "Spa Jnane",
            "Pharmacie Anfa", "Parapharmacie Yasmina", "Institut Bahia", "Spa Menara",
            "Pharmacie Al Qods", "Parapharmacie Rif", "Hôtel Jardin de Fès",
        ][i - 1],
        "customer_type": "professionnel",
        "city": ["Fès", "Fès", "Fès", "Fès", "Fès", "Meknès", "Rabat", "Fès",
                 "Casablanca", "Rabat", "Marrakech", "Marrakech", "Tanger", "Tétouan", "Fès"][i - 1],
        "email": f"client.pro{i:02d}@example.invalid",
    })
for i, name in enumerate(["Salma Benali", "Yasmine Idrissi", "Meryem Alaoui", "Nadia El Fassi", "Imane Tazi"], 1):
    customers.append({
        "id": f"customer_b2c_{i:02d}",
        "name": name,
        "customer_type": "particulier",
        "city": ["Fès", "Rabat", "Casablanca", "Marrakech", "Meknès"][i - 1],
        "email": f"client.b2c{i:02d}@example.invalid",
    })
write_csv("customers.csv", ["id", "name", "customer_type", "city", "email"], customers)

product_rows = []
supplier_rows = []
stock_rows = []
for index, (name, origin, category, price, cost, lead) in enumerate(products, 1):
    code = f"ALY-{index:03d}"
    product_id = f"product_{index:03d}"
    product_rows.append({
        "id": product_id,
        "name": name,
        "default_code": code,
        "origin": origin,
        "categ_id": category,
        "list_price": price,
        "standard_price": cost,
        "barcode": f"611000000{index:04d}",
        "type": "consu",
        "is_storable": "1",
        "sale_ok": "1",
        "purchase_ok": "1",
        "is_published": "1",
    })
    primary_vendor = vendors_by_origin[origin]
    supplier_rows.append({
        "id": f"supplierinfo_{index:03d}_1",
        "product_id": product_id,
        "supplier_id": primary_vendor,
        "min_qty": 1,
        "price": cost,
        "delay": lead,
    })
    if code in backup_codes:
        backup_vendor = "supplier_backup" if primary_vendor != "supplier_backup" else "supplier_europe"
        supplier_rows.append({
            "id": f"supplierinfo_{index:03d}_2",
            "product_id": product_id,
            "supplier_id": backup_vendor,
            "min_qty": 1,
            "price": round(cost * 1.08, 2),
            "delay": 5 if backup_vendor == "supplier_backup" else max(7, lead - 2),
        })
    stock_rows.append({
        "default_code": code,
        "initial_quantity": low_stock.get(code, 18 + (index % 9)),
    })

write_csv("products.csv", [
    "id", "name", "default_code", "origin", "categ_id", "list_price",
    "standard_price", "barcode", "type", "is_storable", "sale_ok",
    "purchase_ok", "is_published",
], product_rows)
write_csv("product_suppliers.csv", [
    "id", "product_id", "supplier_id", "min_qty", "price", "delay",
], supplier_rows)
write_csv("initial_stock.csv", ["default_code", "initial_quantity"], stock_rows)

write_csv("product_images.csv", ["product_id", "image_path"], [
    {"product_id": f"product_{index:03d}", "image_path": f"images/ALY-{index:03d}.png"}
    for index in range(1, len(products) + 1)
])
manual_thresholds = {"ALY-006": 10, "ALY-007": 10, "ALY-008": 12, "ALY-032": 10}
write_csv("replenishment_settings.csv", ["default_code", "manual_threshold"], [
    {"default_code": code, "manual_threshold": threshold}
    for code, threshold in manual_thresholds.items()
])

assert len(products) == 49
assert sum(row["customer_type"] == "professionnel" for row in customers) == 15
assert len(customers) == 20
assert len(backup_codes) == 16
assert len(low_stock) == 4
print(f"CSV générés dans {OUT}: 7 catégories, 5 fournisseurs, 20 clients, "
      f"{len(products)} produits, {len(supplier_rows)} lignes fournisseurs, "
      "seuils et manifeste des illustrations.")
