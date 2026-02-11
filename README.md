# 🧾 Receipt Validator

**OCR-based receipt parsing and fraud detection tool**

A Computer Vision utility that extracts structured data from receipt images and validates integrity to detect potential fraud indicators. Perfect for returns fraud analysis, expense verification, and transaction auditing.

## 🎯 What It Does

1. **Image Preprocessing** - Enhances receipt images for optimal OCR accuracy (adaptive thresholding, denoising)
2. **OCR Extraction** - Pulls text from receipts using Tesseract
3. **Structured Parsing** - Extracts:
   - Store name, address, date, time
   - Receipt/transaction number
   - Line items with prices
   - Subtotal, tax, total
   - Payment method
4. **Fraud Detection** - Validates:
   - Mathematical consistency (subtotal + tax = total)
   - Item totals match subtotal
   - Reasonable tax rates (5-12%)
   - Suspicious patterns (missing fields, abnormal amounts)
   - Calculates confidence score (0-100%)

## 🚀 Why It's Useful

**For Fraud Detection:**
- Automatically flag receipts with mathematical inconsistencies
- Detect altered/fake receipts in returns fraud scenarios
- Batch process thousands of receipts for audit analysis
- Export structured data for ML fraud models

**For Expense Management:**
- Digitize paper receipts
- Validate reimbursement claims
- Archive structured transaction data

**For Research:**
- Dataset creation for receipt analysis ML models
- Benchmark OCR accuracy on financial documents

## 📦 Installation

### Requirements
- Python 3.7+
- Tesseract OCR

**Install Tesseract:**
```bash
# macOS
brew install tesseract

# Ubuntu/Debian
sudo apt-get install tesseract-ocr

# Windows
# Download from: https://github.com/UB-Mannheim/tesseract/wiki
```

**Install Python dependencies:**
```bash
pip install -r requirements.txt
```

## 🔧 Usage

### Basic Usage
```bash
python receipt_validator.py receipt.jpg
```

### With Debug Output
```bash
python receipt_validator.py receipt.png --debug
```
Saves preprocessed image to `/tmp/receipt_preprocessed.png` and shows raw OCR text.

### Save Results to JSON
```bash
python receipt_validator.py receipt.jpg --output results.json
```

### Example Output
```
🔍 Processing: grocery_receipt.jpg

============================================================
📄 RECEIPT DATA
============================================================
Store: WALMART SUPERCENTER
Date: 02/10/2026
Time: 2:35 PM
Receipt #: 7824

📦 Items (5):
  1. BANANAS ORGANIC                          $  3.47
  2. MILK 2% GALLON                           $  4.29
  3. BREAD WHOLE WHEAT                        $  2.99
  4. EGGS LARGE DOZEN                         $  3.89
  5. CHICKEN BREAST LB                        $ 12.45

💰 Totals:
  Subtotal: $27.09
  Tax:      $  2.17
  Total:    $ 29.26

💳 Payment: VISA CREDIT CARD

============================================================
✅ VALIDATION RESULTS
============================================================
Status: ✅ VALID
Confidence: 100%
============================================================
```

### Example with Fraud Detection
```
🔍 Processing: suspicious_receipt.jpg

============================================================
✅ VALIDATION RESULTS
============================================================
Status: ❌ INVALID
Confidence: 55%

🚨 Errors:
  • Total mismatch: $152.00 != $148.73 (subtotal + tax)

⚠️  Warnings:
  • Unusual tax rate: 15.2%
  • Missing receipt number

🔴 Fraud Indicators:
  • Mathematical inconsistency in totals
  • Atypical tax rate
============================================================
```

## 📊 JSON Output Format

```json
{
  "receipt": {
    "store_name": "WALMART SUPERCENTER",
    "date": "02/10/2026",
    "time": "2:35 PM",
    "receipt_number": "7824",
    "items": [
      {
        "description": "BANANAS ORGANIC",
        "quantity": 1,
        "unit_price": 3.47,
        "total_price": 3.47
      }
    ],
    "subtotal": 27.09,
    "tax": 2.17,
    "total": 29.26,
    "payment_method": "VISA CREDIT CARD"
  },
  "validation": {
    "valid": true,
    "confidence": 100,
    "warnings": [],
    "errors": [],
    "fraud_indicators": []
  },
  "processed_at": "2026-02-11T01:15:42.123456"
}
```

## 🎓 How It Helps Kaushik

As a fraud detection scientist at Walmart, this tool directly supports:

1. **Returns Fraud Analysis** - Quickly validate if returned item receipts are legitimate or altered
2. **Receipt Tampering Detection** - Mathematical validation catches photoshopped totals
3. **Batch Processing** - Process thousands of receipts for pattern analysis
4. **ML Pipeline Integration** - Export structured JSON for training fraud detection models
5. **Research & Prototyping** - Quick receipt analysis during fraud investigation research

**Real-world scenario:** Customer returns $200 TV with a receipt. This tool instantly validates if the receipt totals are mathematically sound, checks for anomalies, and flags suspicious patterns - all before processing the return.

## 🔬 Fraud Detection Checks

- ✅ **Math Validation**: Subtotal + Tax = Total (±2¢ rounding)
- ✅ **Item Sum Check**: Individual items sum to subtotal
- ✅ **Tax Rate Validation**: Flags rates outside 3-15% range
- ✅ **Completeness Check**: Detects missing critical fields
- ✅ **Anomaly Detection**: Flags unusual amounts (>$10K)
- ✅ **Pattern Analysis**: No items detected = red flag

## 🛠️ Advanced Usage

### Batch Processing
```python
from receipt_validator import ReceiptValidator
import json
from pathlib import Path

validator = ReceiptValidator()
results = []

for receipt_img in Path("receipts/").glob("*.jpg"):
    receipt_data, validation = validator.process_receipt(str(receipt_img))
    results.append({
        'filename': receipt_img.name,
        'valid': validation['valid'],
        'confidence': validation['confidence'],
        'total': receipt_data.total
    })

# Save batch results
with open('batch_analysis.json', 'w') as f:
    json.dump(results, f, indent=2)
```

### Integration with ML Pipeline
```python
from receipt_validator import ReceiptValidator

validator = ReceiptValidator()
receipt, validation = validator.process_receipt('receipt.jpg')

# Features for fraud ML model
features = {
    'has_receipt_number': receipt.receipt_number is not None,
    'item_count': len(receipt.items),
    'total_amount': receipt.total or 0,
    'tax_rate': (receipt.tax / receipt.subtotal * 100) if receipt.subtotal else 0,
    'math_valid': validation['valid'],
    'confidence_score': validation['confidence'],
    'fraud_indicator_count': len(validation['fraud_indicators'])
}
```

## 🧪 Testing

Test with sample receipts from various retailers to benchmark accuracy:
- Grocery stores (Walmart, Target, Kroger)
- Gas stations
- Restaurants
- Online order receipts (printed PDFs)

## 📈 Future Enhancements

- [ ] Multi-language OCR support
- [ ] Receipt template learning (store-specific parsing)
- [ ] Duplicate receipt detection (image hashing)
- [ ] Serial number validation
- [ ] Store logo recognition for authenticity
- [ ] ML-based fraud scoring model

## 🤝 Contributing

Suggestions and improvements welcome! This tool is designed for fraud research and detection use cases.

## ⚠️ Limitations

- OCR accuracy depends on image quality
- Works best with standard US receipt formats
- Requires clear, well-lit images
- May struggle with thermal paper receipts (faded)
- Item quantity extraction is simplified (assumes 1)

## 📝 License

MIT License - Free to use for research, commercial, and fraud detection purposes.

---

**Built by Mushy ✨ for Kaushik**  
*Part of the Nightly Builder series - Computer Vision Wednesday*
