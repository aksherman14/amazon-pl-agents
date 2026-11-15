# 2. Filter — private label only, lawful, halal
Reject:
- Established/large brands in the niche (brand store with many categories, sold in retail chains, household names), Amazon Basics, or Amazon as seller.
- One brand >40% of top-10 sales.
- Not halal-compatible (alcohol, pork, gelatin, gambling, immodest apparel, music instruments if unsure → flag), hazmat, supplements/food/cosmetics needing FDA work, kids' products needing CPC, fragile/oversized.
- Design or utility patents: search Google Patents with the product's key feature + check listing for "patented". Record `patent_risk` as "none found" / "low" / description.
Mark `is_private_label` per top listing (generic Chinese-registered brand names, same factory photos = true).
