#!/usr/bin/env python3
"""
Demo script - Generate a synthetic receipt image for testing
"""

from PIL import Image, ImageDraw, ImageFont
import random

def create_demo_receipt(filename='demo_receipt.png', fraudulent=False):
    """Generate a synthetic receipt image for testing"""
    
    # Create white background
    width, height = 600, 900
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Try to use a monospace font, fall back to default
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Courier.dfont', 24)
        font_small = ImageFont.truetype('/System/Library/Fonts/Courier.dfont', 20)
    except:
        font = ImageFont.load_default()
        font_small = font
    
    y = 40
    line_height = 30
    
    def draw_text(text, centered=False):
        nonlocal y
        if centered:
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            x = (width - text_width) // 2
        else:
            x = 50
        draw.text((x, y), text, fill='black', font=font)
        y += line_height
    
    def draw_line():
        nonlocal y
        draw.line([(50, y), (width-50, y)], fill='black', width=2)
        y += line_height
    
    # Header
    draw_text("WALMART SUPERCENTER", centered=True)
    y += 10
    draw_text("123 Main Street", centered=True)
    draw_text("Anytown, CA 94000", centered=True)
    y += 20
    draw_line()
    
    # Date and transaction info
    draw_text("Date: 02/10/2026")
    draw_text("Time: 2:35 PM")
    draw_text("Receipt #: 7824")
    draw_text("Cashier: Sarah M.")
    y += 10
    draw_line()
    
    # Items
    items = [
        ("BANANAS ORGANIC", 3.47),
        ("MILK 2% GALLON", 4.29),
        ("BREAD WHOLE WHEAT", 2.99),
        ("EGGS LARGE DOZEN", 3.89),
        ("CHICKEN BREAST LB", 12.45),
    ]
    
    subtotal = sum(price for _, price in items)
    
    for item, price in items:
        draw_text(f"{item:<30}${price:>6.2f}")
    
    y += 10
    draw_line()
    
    # Totals
    tax_rate = 0.08  # 8% tax
    tax = subtotal * tax_rate
    total = subtotal + tax
    
    # Introduce fraud if requested
    if fraudulent:
        # Make total not match subtotal + tax
        total = total + random.uniform(5, 20)  # Add extra amount
        tax_rate = 0.152  # Unrealistic tax rate
        tax = subtotal * tax_rate
    
    draw_text(f"SUBTOTAL          ${subtotal:>8.2f}")
    draw_text(f"TAX ({tax_rate*100:.1f}%)       ${tax:>8.2f}")
    y += 5
    draw_text(f"TOTAL             ${total:>8.2f}")
    y += 20
    draw_line()
    
    # Payment
    draw_text("PAYMENT METHOD:")
    draw_text("VISA CREDIT CARD ****1234")
    y += 20
    draw_text("Thank you for shopping!", centered=True)
    
    # Add some noise to make it look more realistic
    pixels = img.load()
    for _ in range(1000):
        x = random.randint(0, width-1)
        y_noise = random.randint(0, height-1)
        gray = random.randint(200, 255)
        pixels[x, y_noise] = (gray, gray, gray)
    
    # Save
    img.save(filename)
    print(f"✅ Generated {'fraudulent' if fraudulent else 'valid'} receipt: {filename}")
    return filename

if __name__ == '__main__':
    # Generate both valid and fraudulent receipts
    print("🧾 Generating demo receipts...\n")
    
    valid = create_demo_receipt('demo_receipt_valid.png', fraudulent=False)
    fraud = create_demo_receipt('demo_receipt_fraud.png', fraudulent=True)
    
    print("\n" + "="*60)
    print("🎯 Demo receipts generated!")
    print("="*60)
    print(f"\nValid receipt:      {valid}")
    print(f"Fraudulent receipt: {fraud}")
    print("\nTest them with:")
    print(f"  python receipt_validator.py {valid}")
    print(f"  python receipt_validator.py {fraud}")
    print("="*60)
