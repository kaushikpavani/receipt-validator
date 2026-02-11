#!/usr/bin/env python3
"""
Receipt Validator - OCR-based receipt parsing and fraud detection
Extracts structured data from receipt images and validates integrity
"""

import re
import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime

try:
    from PIL import Image
    import pytesseract
    import cv2
    import numpy as np
except ImportError:
    print("⚠️  Missing dependencies. Run: pip install -r requirements.txt")
    exit(1)


@dataclass
class ReceiptItem:
    """Individual line item on receipt"""
    description: str
    quantity: int
    unit_price: float
    total_price: float


@dataclass
class ReceiptData:
    """Structured receipt data"""
    store_name: Optional[str] = None
    store_address: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    receipt_number: Optional[str] = None
    items: List[ReceiptItem] = None
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    total: Optional[float] = None
    payment_method: Optional[str] = None
    
    def __post_init__(self):
        if self.items is None:
            self.items = []


class ReceiptValidator:
    """Parse and validate receipt images"""
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """Enhance image for better OCR accuracy"""
        img = cv2.imread(image_path)
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Denoise
        denoised = cv2.fastNlMeansDenoising(thresh)
        
        if self.debug:
            cv2.imwrite('/tmp/receipt_preprocessed.png', denoised)
            print("📷 Preprocessed image saved to /tmp/receipt_preprocessed.png")
        
        return denoised
    
    def extract_text(self, image_path: str) -> str:
        """Extract text from receipt image using OCR"""
        preprocessed = self.preprocess_image(image_path)
        
        # Use Tesseract with receipt-optimized config
        custom_config = r'--oem 3 --psm 6'
        text = pytesseract.image_to_string(preprocessed, config=custom_config)
        
        if self.debug:
            print("\n📄 Raw OCR Text:")
            print("=" * 50)
            print(text)
            print("=" * 50)
        
        return text
    
    def parse_receipt(self, text: str) -> ReceiptData:
        """Parse structured data from OCR text"""
        receipt = ReceiptData()
        lines = text.split('\n')
        
        # Extract store name (usually first non-empty line)
        for line in lines[:5]:
            if line.strip() and len(line.strip()) > 3:
                receipt.store_name = line.strip()
                break
        
        # Extract date patterns
        date_pattern = r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b'
        for line in lines:
            match = re.search(date_pattern, line)
            if match:
                receipt.date = match.group(1)
                break
        
        # Extract time patterns
        time_pattern = r'\b(\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?)\b'
        for line in lines:
            match = re.search(time_pattern, line, re.IGNORECASE)
            if match:
                receipt.time = match.group(1)
                break
        
        # Extract receipt/transaction number
        receipt_num_pattern = r'(?:RECEIPT|TRANS|ORDER|#)\s*:?\s*(\d+)'
        for line in lines:
            match = re.search(receipt_num_pattern, line, re.IGNORECASE)
            if match:
                receipt.receipt_number = match.group(1)
                break
        
        # Extract monetary values
        price_pattern = r'\$?\s*(\d+\.\d{2})'
        
        # Extract totals
        for line in lines:
            line_lower = line.lower()
            if 'subtotal' in line_lower or 'sub total' in line_lower:
                match = re.search(price_pattern, line)
                if match:
                    receipt.subtotal = float(match.group(1))
            elif 'tax' in line_lower and 'total' not in line_lower:
                match = re.search(price_pattern, line)
                if match:
                    receipt.tax = float(match.group(1))
            elif 'total' in line_lower and 'sub' not in line_lower:
                match = re.search(price_pattern, line)
                if match:
                    receipt.total = float(match.group(1))
        
        # Extract line items (simplified - looks for lines with prices)
        for line in lines:
            # Skip lines with total/tax keywords
            if any(kw in line.lower() for kw in ['total', 'tax', 'subtotal', 'change', 'cash', 'card']):
                continue
            
            # Look for price pattern in line
            prices = re.findall(price_pattern, line)
            if len(prices) >= 1:
                # Extract item description (text before price)
                desc_match = re.search(r'^(.*?)\s*\$?\s*\d+\.\d{2}', line)
                if desc_match:
                    description = desc_match.group(1).strip()
                    if len(description) > 2:  # Ignore very short descriptions
                        item = ReceiptItem(
                            description=description,
                            quantity=1,  # Could be enhanced to extract quantity
                            unit_price=float(prices[-1]),
                            total_price=float(prices[-1])
                        )
                        receipt.items.append(item)
        
        # Extract payment method
        for line in lines:
            line_lower = line.lower()
            if any(pm in line_lower for pm in ['visa', 'mastercard', 'amex', 'discover', 'card', 'cash', 'credit', 'debit']):
                receipt.payment_method = line.strip()
                break
        
        return receipt
    
    def validate_receipt(self, receipt: ReceiptData) -> Dict[str, any]:
        """Validate receipt integrity and detect potential fraud indicators"""
        validation = {
            'valid': True,
            'confidence': 100,
            'warnings': [],
            'errors': [],
            'fraud_indicators': []
        }
        
        # Check if total matches subtotal + tax
        if receipt.subtotal and receipt.tax and receipt.total:
            calculated_total = receipt.subtotal + receipt.tax
            difference = abs(calculated_total - receipt.total)
            
            if difference > 0.02:  # Allow 2 cent rounding difference
                validation['errors'].append(
                    f"Total mismatch: ${receipt.total:.2f} != ${calculated_total:.2f} (subtotal + tax)"
                )
                validation['fraud_indicators'].append("Mathematical inconsistency in totals")
                validation['valid'] = False
                validation['confidence'] -= 30
        
        # Check if items sum to subtotal
        if receipt.items and receipt.subtotal:
            items_total = sum(item.total_price for item in receipt.items)
            difference = abs(items_total - receipt.subtotal)
            
            if difference > 0.50:  # Allow small difference for missing items
                validation['warnings'].append(
                    f"Items total (${items_total:.2f}) differs from subtotal (${receipt.subtotal:.2f})"
                )
                validation['confidence'] -= 10
        
        # Check for missing critical fields
        if not receipt.date:
            validation['warnings'].append("Missing date")
            validation['confidence'] -= 15
        
        if not receipt.store_name:
            validation['warnings'].append("Missing store name")
            validation['confidence'] -= 10
        
        if not receipt.receipt_number:
            validation['warnings'].append("Missing receipt number")
            validation['confidence'] -= 10
        
        # Check for suspicious patterns
        if len(receipt.items) == 0:
            validation['warnings'].append("No items detected")
            validation['fraud_indicators'].append("No line items found")
            validation['confidence'] -= 20
        
        # Check for unrealistic totals
        if receipt.total and receipt.total > 10000:
            validation['warnings'].append("Unusually high total amount")
            validation['fraud_indicators'].append("Abnormal transaction amount")
            validation['confidence'] -= 15
        
        # Tax rate validation (typical range 5-12% in US)
        if receipt.subtotal and receipt.tax and receipt.subtotal > 0:
            tax_rate = (receipt.tax / receipt.subtotal) * 100
            if tax_rate < 3 or tax_rate > 15:
                validation['warnings'].append(
                    f"Unusual tax rate: {tax_rate:.2f}%"
                )
                validation['fraud_indicators'].append("Atypical tax rate")
                validation['confidence'] -= 10
        
        validation['confidence'] = max(0, validation['confidence'])
        
        return validation
    
    def process_receipt(self, image_path: str) -> Tuple[ReceiptData, Dict]:
        """Complete receipt processing pipeline"""
        print(f"\n🔍 Processing: {image_path}")
        
        # Extract text
        text = self.extract_text(image_path)
        
        # Parse data
        receipt = self.parse_receipt(text)
        
        # Validate
        validation = self.validate_receipt(receipt)
        
        return receipt, validation
    
    def print_results(self, receipt: ReceiptData, validation: Dict):
        """Pretty print receipt data and validation results"""
        print("\n" + "="*60)
        print("📄 RECEIPT DATA")
        print("="*60)
        
        if receipt.store_name:
            print(f"Store: {receipt.store_name}")
        if receipt.date:
            print(f"Date: {receipt.date}")
        if receipt.time:
            print(f"Time: {receipt.time}")
        if receipt.receipt_number:
            print(f"Receipt #: {receipt.receipt_number}")
        
        if receipt.items:
            print(f"\n📦 Items ({len(receipt.items)}):")
            for idx, item in enumerate(receipt.items, 1):
                print(f"  {idx}. {item.description[:40]:<40} ${item.total_price:>7.2f}")
        
        print(f"\n💰 Totals:")
        if receipt.subtotal:
            print(f"  Subtotal: ${receipt.subtotal:.2f}")
        if receipt.tax:
            print(f"  Tax:      ${receipt.tax:.2f}")
        if receipt.total:
            print(f"  Total:    ${receipt.total:.2f}")
        
        if receipt.payment_method:
            print(f"\n💳 Payment: {receipt.payment_method}")
        
        print("\n" + "="*60)
        print("✅ VALIDATION RESULTS")
        print("="*60)
        
        status = "✅ VALID" if validation['valid'] else "❌ INVALID"
        print(f"Status: {status}")
        print(f"Confidence: {validation['confidence']}%")
        
        if validation['errors']:
            print("\n🚨 Errors:")
            for error in validation['errors']:
                print(f"  • {error}")
        
        if validation['warnings']:
            print("\n⚠️  Warnings:")
            for warning in validation['warnings']:
                print(f"  • {warning}")
        
        if validation['fraud_indicators']:
            print("\n🔴 Fraud Indicators:")
            for indicator in validation['fraud_indicators']:
                print(f"  • {indicator}")
        
        print("="*60)


def main():
    parser = argparse.ArgumentParser(
        description='Receipt Validator - Parse and validate receipt images',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s receipt.jpg
  %(prog)s receipt.png --debug
  %(prog)s receipt.jpg --output receipt_data.json
        """
    )
    
    parser.add_argument('image', help='Path to receipt image')
    parser.add_argument('--debug', action='store_true', 
                       help='Enable debug output')
    parser.add_argument('--output', '-o', 
                       help='Save results to JSON file')
    
    args = parser.parse_args()
    
    # Check if image exists
    if not Path(args.image).exists():
        print(f"❌ Error: Image not found: {args.image}")
        return 1
    
    # Process receipt
    validator = ReceiptValidator(debug=args.debug)
    receipt, validation = validator.process_receipt(args.image)
    
    # Print results
    validator.print_results(receipt, validation)
    
    # Save to JSON if requested
    if args.output:
        output_data = {
            'receipt': asdict(receipt),
            'validation': validation,
            'processed_at': datetime.now().isoformat()
        }
        
        with open(args.output, 'w') as f:
            json.dump(output_data, f, indent=2)
        
        print(f"\n💾 Results saved to: {args.output}")
    
    return 0 if validation['valid'] else 1


if __name__ == '__main__':
    exit(main())
