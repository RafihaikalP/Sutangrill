"""brand.py - design token SutanGrill (dipakai konsisten di notebook dan dashboard)."""
BRAND = {
    "primary":   "#9E1B1E",  # Chili Maroon
    "secondary": "#D9822B",  # Turmeric Gold
    "success":   "#2E6F40",  # Banana Leaf Green
    "warning":   "#D9822B",  # = secondary (peringatan)
    "danger":    "#9E1B1E",  # = primary (kritis)
    "neutral":   "#231F20",  # Charcoal Ink
    "bg":        "#FAF6F0",  # Coconut Cream
    "muted":     "#8C857B",  # abu hangat: warna dasar grafik (agar maroon/emas hanya untuk sorotan)
    "grid":      "#E4DDD3",  # garis grid halus
}
FONT_HEADING = "Fraunces"
FONT_BODY = "Plus Jakarta Sans"


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_):
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


if __name__ == "__main__":
    import pandas as pd
    pairs = [("Teks Charcoal di atas Cream", "neutral", "bg"), ("Teks Maroon di atas Cream", "primary", "bg"),
             ("Teks Gold di atas Cream", "secondary", "bg"), ("Teks Hijau di atas Cream", "success", "bg"),
             ("Teks Cream di atas Maroon", "bg", "primary"), ("Teks Charcoal di atas Gold", "neutral", "secondary"),
             ("Teks Cream di atas Hijau", "bg", "success")]
    rows = [[n, BRAND[f], BRAND[b], round(contrast(BRAND[f], BRAND[b]), 2),
             "Lulus 4,5:1" if contrast(BRAND[f], BRAND[b]) >= 4.5 else
             ("Hanya teks besar/ikon (3:1)" if contrast(BRAND[f], BRAND[b]) >= 3 else "Gagal")]
            for n, f, b in pairs]
    df = pd.DataFrame(rows, columns=["pasangan", "depan", "belakang", "rasio", "status"])
    df.to_csv("reports/contrast_check.csv", index=False)
    print(df.to_string(index=False))
