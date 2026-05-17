#!/usr/bin/env bash
# CRUD Operations Test Suite (Linux/Mac)

set -e

API_URL="http://localhost:8000"
PROXY_URL="http://localhost"
PASS=0
FAIL=0

pass() { echo -e "\033[32m[PASS]\033[0m $1"; PASS=$((PASS + 1)); }
fail() { echo -e "\033[31m[FAIL]\033[0m $1 - $2"; FAIL=$((FAIL + 1)); }

echo "========================================"
echo "  CRUD Operations Test Suite"
echo "========================================"

# Health Checks
echo ""
echo "--- Health Checks ---"
if curl -sf "$API_URL/health" > /dev/null 2>&1; then
    pass "API Health"
else
    fail "API Health" "Unable to connect"
fi

if curl -sf "$PROXY_URL/health" > /dev/null 2>&1; then
    pass "Nginx Proxy Health"
else
    fail "Nginx Proxy Health" "Unable to connect"
fi

# CREATE (v1)
echo ""
echo "--- CREATE (v1) ---"
RESP=$(curl -sf -X POST "$API_URL/api/v1/items" -H "Content-Type: application/json" -d '{"name":"Test Item","description":"A test item"}')
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"name"'; then
    pass "Create item (v1)"
else
    fail "Create item (v1)" "Response: $RESP"
fi

# CREATE (v2)
echo ""
echo "--- CREATE (v2) ---"
RESP=$(curl -sf -X POST "$API_URL/api/v2/items" -H "Content-Type: application/json" -d '{"name":"Category Item","description":"With category","category":"test","priority":3}')
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"category"'; then
    pass "Create item (v2 with category)"
else
    fail "Create item (v2 with category)" "Response: $RESP"
fi

RESP=$(curl -sf -X POST "$API_URL/api/v2/items" -H "Content-Type: application/json" -d '{"name":"High Priority","description":"Urgent","category":"urgent","priority":10}')
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"priority":10'; then
    pass "Create item (v2 high priority)"
else
    fail "Create item (v2 high priority)" "Response: $RESP"
fi

# READ (v1)
echo ""
echo "--- READ (v1) ---"
RESP=$(curl -sf "$API_URL/api/v1/items")
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"name"'; then
    pass "Get all items (v1)"
else
    fail "Get all items (v1)" "Response: $RESP"
fi

# READ (v2)
echo ""
echo "--- READ (v2) ---"
RESP=$(curl -sf "$API_URL/api/v2/items")
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"name"'; then
    pass "Get all items (v2)"
else
    fail "Get all items (v2)" "Response: $RESP"
fi

RESP=$(curl -sf "$API_URL/api/v2/items?category=test")
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"category":"test"'; then
    pass "Filter by category (v2)"
else
    fail "Filter by category (v2)" "Response: $RESP"
fi

# UPDATE (v1)
echo ""
echo "--- UPDATE (v1) ---"
ITEM_ID=$(curl -sf -X POST "$API_URL/api/v1/items" -H "Content-Type: application/json" -d '{"name":"Update Test"}' | grep -o '"id":"[^"]*"' | cut -d'"' -f4)
RESP=$(curl -sf -X PUT "$API_URL/api/v1/items/$ITEM_ID" -H "Content-Type: application/json" -d '{"name":"Updated Name"}')
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"Updated Name"'; then
    pass "Update item (v1)"
else
    fail "Update item (v1)" "Response: $RESP"
fi

# DELETE (v1)
echo ""
echo "--- DELETE (v1) ---"
ITEM_ID=$(curl -sf -X POST "$API_URL/api/v1/items" -H "Content-Type: application/json" -d '{"name":"Delete Test"}' | grep -o '"id":"[^"]*"' | cut -d'"' -f4)
HTTP_CODE=$(curl -sf -o /dev/null -w "%{http_code}" -X DELETE "$API_URL/api/v1/items/$ITEM_ID")
if [ "$HTTP_CODE" = "204" ]; then
    pass "Delete item (v1)"
else
    fail "Delete item (v1)" "HTTP code: $HTTP_CODE"
fi

HTTP_CODE=$(curl -sf -o /dev/null -w "%{http_code}" "$API_URL/api/v1/items/$ITEM_ID" || true)
if [ "$HTTP_CODE" = "404" ]; then
    pass "Get deleted item returns 404 (expected)"
else
    fail "Get deleted item returns 404 (expected)" "HTTP code: $HTTP_CODE"
fi

# BATCH CREATE (v2)
echo ""
echo "--- BATCH CREATE (v2) ---"
RESP=$(curl -sf -X POST "$API_URL/api/v2/items/batch" -H "Content-Type: application/json" -d '[{"name":"Batch 1","category":"test","priority":1},{"name":"Batch 2","category":"test","priority":2}]')
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"name"'; then
    pass "Batch create 2 items"
else
    fail "Batch create 2 items" "Response: $RESP"
fi

# NGINX PROXY
echo ""
echo "--- NGINX PROXY ---"
RESP=$(curl -sf "$PROXY_URL/api/v1/items")
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"name"'; then
    pass "Proxy v1 items"
else
    fail "Proxy v1 items" "Unable to connect"
fi

RESP=$(curl -sf "$PROXY_URL/api/v2/items")
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"name"'; then
    pass "Proxy v2 items"
else
    fail "Proxy v2 items" "Unable to connect"
fi

RESP=$(curl -sf "$PROXY_URL/health")
if [ $? -eq 0 ] && echo "$RESP" | grep -q '"healthy"'; then
    pass "Proxy health"
else
    fail "Proxy health" "Unable to connect"
fi

# RATE LIMITING
echo ""
echo "--- RATE LIMITING (sending 25 rapid requests) ---"
RATE_LIMITED=false
for i in $(seq 1 25); do
    HTTP_CODE=$(curl -sf -o /dev/null -w "%{http_code}" "$PROXY_URL/api/v1/items" || true)
    if [ "$HTTP_CODE" = "429" ]; then
        RATE_LIMITED=true
        break
    fi
done
if [ "$RATE_LIMITED" = true ]; then
    pass "Rate limit triggered (429 Too Many Requests)"
else
    fail "Rate limit not triggered" "Expected 429 after rapid requests"
fi

# Results
echo ""
echo "========================================"
echo "  Results: $PASS passed, $FAIL failed"
echo "========================================"

if [ $FAIL -gt 0 ]; then
    exit 1
fi
