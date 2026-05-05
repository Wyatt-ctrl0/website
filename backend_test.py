"""
Backend API tests for Knack Drops Shopify Theme Preview
Tests all endpoints: preview rendering, cart, products, theme files, compatibility
"""

import requests
import sys
from typing import Dict, Any, List

# Public endpoint from frontend/.env
BASE_URL = "https://drop-commerce-37.preview.emergentagent.com/api"

class KnackAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests: List[Dict[str, Any]] = []
        
    def test(self, name: str, method: str, endpoint: str, expected_status: int = 200, 
             data: Any = None, headers: Dict = None, validate_fn = None) -> tuple[bool, Any]:
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}" if not endpoint.startswith("http") else endpoint
        if headers is None:
            headers = {'Content-Type': 'application/json'}
        
        self.tests_run += 1
        print(f"\n🔍 Test {self.tests_run}: {name}")
        print(f"   {method} {endpoint}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            # Check status code
            if response.status_code != expected_status:
                print(f"   ❌ FAILED - Expected status {expected_status}, got {response.status_code}")
                self.failed_tests.append({
                    "name": name,
                    "endpoint": endpoint,
                    "expected": expected_status,
                    "actual": response.status_code,
                    "error": f"Status code mismatch"
                })
                return False, None
            
            # Parse response
            result = None
            if 'application/json' in response.headers.get('Content-Type', ''):
                result = response.json()
            elif 'text/html' in response.headers.get('Content-Type', ''):
                result = response.text
            elif 'application/zip' in response.headers.get('Content-Type', ''):
                result = response.content
            else:
                result = response.text
            
            # Custom validation
            if validate_fn:
                validation_result = validate_fn(result, response)
                if not validation_result:
                    print(f"   ❌ FAILED - Validation failed")
                    self.failed_tests.append({
                        "name": name,
                        "endpoint": endpoint,
                        "error": "Custom validation failed"
                    })
                    return False, result
            
            self.tests_passed += 1
            print(f"   ✅ PASSED")
            return True, result
            
        except requests.exceptions.Timeout:
            print(f"   ❌ FAILED - Request timeout")
            self.failed_tests.append({"name": name, "endpoint": endpoint, "error": "Timeout"})
            return False, None
        except Exception as e:
            print(f"   ❌ FAILED - {str(e)}")
            self.failed_tests.append({"name": name, "endpoint": endpoint, "error": str(e)})
            return False, None
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "="*70)
        print(f"📊 TEST SUMMARY")
        print(f"   Total: {self.tests_run}")
        print(f"   Passed: {self.tests_passed} ✅")
        print(f"   Failed: {len(self.failed_tests)} ❌")
        print(f"   Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        
        if self.failed_tests:
            print("\n❌ FAILED TESTS:")
            for ft in self.failed_tests:
                print(f"   • {ft['name']}")
                print(f"     Endpoint: {ft['endpoint']}")
                print(f"     Error: {ft.get('error', 'Unknown')}")
        print("="*70)
        
        return len(self.failed_tests) == 0


def main():
    tester = KnackAPITester()
    
    print("="*70)
    print("🧪 KNACK DROPS SHOPIFY THEME - BACKEND API TESTS")
    print("="*70)
    
    # 1. Health check
    tester.test("Health check", "GET", "", 200, 
                validate_fn=lambda r, resp: r.get("ok") == True)
    
    # 2. Products endpoint - should return >= 6 products
    success, products = tester.test("List products", "GET", "products", 200,
                                     validate_fn=lambda r, resp: isinstance(r, list) and len(r) >= 6)
    if success and products:
        print(f"   📦 Found {len(products)} products")
        for p in products[:3]:
            print(f"      • {p.get('title')} (${p.get('price')})")
    
    # 3. Preview rendering - Home page
    tester.test("Render home page", "GET", "preview/index", 200,
                validate_fn=lambda r, resp: isinstance(r, str) and len(r) > 1000 and "<!doctype html>" in r.lower())
    
    # 4. Preview rendering - Product PDP
    tester.test("Render product PDP (Stoneware Mug)", "GET", "preview/product/stoneware-mug-12oz", 200,
                validate_fn=lambda r, resp: isinstance(r, str) and "Stoneware Mug" in r)
    
    # 5. Preview rendering - All templates
    templates = ["collection", "cart", "page", "page.contact", "search", "404", "blog", "article", "list-collections"]
    for template in templates:
        tester.test(f"Render template: {template}", "GET", f"preview/{template}", 200,
                    validate_fn=lambda r, resp: isinstance(r, str) and len(r) > 500)
    
    # 6. Theme file tree
    success, tree = tester.test("Get theme file tree", "GET", "theme/tree", 200,
                                 validate_fn=lambda r, resp: isinstance(r, dict) and "children" in r)
    if success and tree:
        folders = [c["name"] for c in tree.get("children", []) if c.get("type") == "dir"]
        print(f"   📁 Found folders: {', '.join(folders[:5])}")
    
    # 7. Theme file content
    tester.test("Get theme file (layout/theme.liquid)", "GET", "theme/file?path=layout/theme.liquid", 200,
                validate_fn=lambda r, resp: isinstance(r, str) and "content_for_header" in r and "content_for_layout" in r)
    
    # 8. Theme compatibility check
    success, check = tester.test("Theme compatibility check", "GET", "theme/check", 200,
                                  validate_fn=lambda r, resp: isinstance(r, dict) and "summary" in r)
    if success and check:
        summary = check.get("summary", {})
        print(f"   ✓ Passes: {summary.get('passes')}, Warnings: {summary.get('warnings')}, Errors: {summary.get('errors')}")
        if summary.get("errors", 1) != 0:
            print(f"   ⚠️  Expected 0 errors, got {summary.get('errors')}")
            tester.failed_tests.append({
                "name": "Theme compatibility - zero errors",
                "endpoint": "theme/check",
                "error": f"Expected 0 errors, got {summary.get('errors')}"
            })
        if summary.get("passes", 0) < 40:
            print(f"   ⚠️  Expected > 40 passes, got {summary.get('passes')}")
            tester.failed_tests.append({
                "name": "Theme compatibility - passes > 40",
                "endpoint": "theme/check",
                "error": f"Expected > 40 passes, got {summary.get('passes')}"
            })
    
    # 9. Theme zip download
    success, zip_content = tester.test("Download theme.zip", "GET", "theme.zip", 200,
                                        validate_fn=lambda r, resp: isinstance(r, bytes) and len(r) > 10000 and resp.headers.get('Content-Type') == 'application/zip')
    if success and zip_content:
        print(f"   📦 Theme zip size: {len(zip_content):,} bytes")
    
    # 10. Cart APIs - Add to cart
    success, cart = tester.test("Add product to cart", "POST", "preview/cart/add.js", 200,
                                 data={"id": 10010, "quantity": 1},
                                 validate_fn=lambda r, resp: isinstance(r, dict) and r.get("item_count") == 1)
    if success and cart:
        print(f"   🛒 Cart item count: {cart.get('item_count')}, Total: ${cart.get('total_price')}")
    
    # 11. Cart APIs - Get cart
    success, cart = tester.test("Get cart", "GET", "preview/cart.js", 200,
                                 validate_fn=lambda r, resp: isinstance(r, dict) and r.get("item_count") >= 1)
    if success and cart:
        print(f"   🛒 Cart has {len(cart.get('items', []))} items")
    
    # 12. Cart APIs - Change quantity (remove item)
    tester.test("Remove item from cart", "POST", "preview/cart/change.js", 200,
                data={"id": "10010", "quantity": 0},
                validate_fn=lambda r, resp: isinstance(r, dict) and r.get("item_count") == 0)
    
    # Print summary
    all_passed = tester.print_summary()
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
