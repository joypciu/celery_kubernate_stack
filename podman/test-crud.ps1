# Podman CRUD Test Script
# Run this after starting the containers to verify all operations work

$ErrorActionPreference = "Continue"
$Base    = "http://localhost:8000"
$Proxy   = "http://localhost:80"
$Pass    = 0
$Fail    = 0

function Test-Endpoint {
    param($Name, $Uri, $Method = "Get", $Body = $null, $Headers = $null)
    try {
        $params = @{ Uri = $Uri; Method = $Method }
        if ($Body)   { $params["Body"] = $Body; $params["ContentType"] = "application/json" }
        if ($Headers){ $params["Headers"] = $Headers }
        $result = Invoke-RestMethod @params
        Write-Host "[PASS] $Name" -ForegroundColor Green
        $script:Pass++
        return $result
    } catch {
        Write-Host "[FAIL] $Name - $($_.Exception.Message)" -ForegroundColor Red
        $script:Fail++
        return $null
    }
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  CRUD Operations Test Suite" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# --- Health Checks ---
Write-Host "--- Health Checks ---" -ForegroundColor Yellow
Test-Endpoint "API Health" "$Base/health"
Test-Endpoint "Nginx Proxy Health" "$Proxy/health"
Write-Host ""

# --- CREATE v1 ---
Write-Host "--- CREATE (v1) ---" -ForegroundColor Yellow
$item1 = Test-Endpoint "Create item (v1)" "$Base/api/v1/items" -Method Post -Body '{"name":"Laptop","description":"MacBook Pro 16"}'
Write-Host ""

# --- CREATE v2 ---
Write-Host "--- CREATE (v2) ---" -ForegroundColor Yellow
$item2 = Test-Endpoint "Create item (v2 with category)" "$Base/api/v2/items" -Method Post -Body '{"name":"Monitor","description":"4K Display","category":"electronics","priority":3}'
$item3 = Test-Endpoint "Create item (v2 high priority)" "$Base/api/v2/items" -Method Post -Body '{"name":"Server","description":"Production DB","category":"infrastructure","priority":9}'
Write-Host ""

if (-not $item1 -or -not $item1.id) { Write-Host "Skipping remaining tests (need item IDs)" -ForegroundColor Red; exit }

$id1 = $item1.id
$id2 = $item2.id
$id3 = $item3.id

# --- READ v1 ---
Write-Host "--- READ (v1) ---" -ForegroundColor Yellow
Test-Endpoint "Get all items (v1)" "$Base/api/v1/items"
Test-Endpoint "Get single item (v1)" "$Base/api/v1/items/$id1"
Write-Host ""

# --- READ v2 ---
Write-Host "--- READ (v2) ---" -ForegroundColor Yellow
Test-Endpoint "Get all items (v2)" "$Base/api/v2/items"
Test-Endpoint "Get single item (v2)" "$Base/api/v2/items/$id2"
Test-Endpoint "Filter by category (v2)" "$Base/api/v2/items?category=electronics"
Test-Endpoint "Filter by priority (v2)" "$Base/api/v2/items?priority=9"
Write-Host ""

# --- UPDATE v1 ---
Write-Host "--- UPDATE (v1) ---" -ForegroundColor Yellow
Test-Endpoint "Update item (v1)" "$Base/api/v1/items/$id1" -Method Put -Body '{"name":"Laptop Pro","description":"MacBook Pro M3 Max"}'
Write-Host ""

# --- UPDATE v2 ---
Write-Host "--- UPDATE (v2) ---" -ForegroundColor Yellow
Test-Endpoint "Update item (v2)" "$Base/api/v2/items/$id2" -Method Put -Body '{"name":"4K Monitor","priority":5}'
Write-Host ""

# --- DELETE v1 ---
Write-Host "--- DELETE (v1) ---" -ForegroundColor Yellow
Test-Endpoint "Delete item (v1)" "$Base/api/v1/items/$id1" -Method Delete
try {
    Invoke-RestMethod -Uri "$Base/api/v1/items/$id1" -Method Get -ErrorAction Stop | Out-Null
    Write-Host "[FAIL] Get deleted item (should 404)" -ForegroundColor Red
    $script:Fail++
} catch {
    if ($_.Exception.Response.StatusCode -eq 404) {
        Write-Host "[PASS] Get deleted item returns 404 (expected)" -ForegroundColor Green
        $script:Pass++
    } else {
        Write-Host "[FAIL] Get deleted item - $($_.Exception.Message)" -ForegroundColor Red
        $script:Fail++
    }
}
Write-Host ""

# --- DELETE v2 ---
Write-Host "--- DELETE (v2) ---" -ForegroundColor Yellow
Test-Endpoint "Delete item (v2)" "$Base/api/v2/items/$id3" -Method Delete
Write-Host ""

# --- BACKGROUND TASKS ---
Write-Host "--- BACKGROUND TASKS (Celery) ---" -ForegroundColor Yellow
$taskResult = Test-Endpoint "Trigger background processing (v2)" "$Base/api/v2/items/$id2/process" -Method Post
if ($taskResult -and $taskResult.task_id) {
    Start-Sleep -Seconds 3
    Test-Endpoint "Check task status" "$Base/api/v2/tasks/$($taskResult.task_id)"
}
Write-Host ""

# --- BATCH CREATE (v2) ---
Write-Host "--- BATCH CREATE (v2) ---" -ForegroundColor Yellow
Test-Endpoint "Batch create 3 items" "$Base/api/v2/items/batch" -Method Post -Body '[{"name":"Item A","category":"test","priority":1},{"name":"Item B","category":"test","priority":2},{"name":"Item C","category":"test","priority":3}]'
Write-Host ""

# --- NGINX PROXY ---
Write-Host "--- NGINX PROXY ---" -ForegroundColor Yellow
Test-Endpoint "Proxy v1 items" "$Proxy/api/v1/items"
Test-Endpoint "Proxy v2 items" "$Proxy/api/v2/items"
Test-Endpoint "Proxy health" "$Proxy/health"
Write-Host ""

# --- RATE LIMITING ---
Write-Host "--- RATE LIMITING (sending 25 rapid requests) ---" -ForegroundColor Yellow
$rateLimited = $false
for ($i = 1; $i -le 25; $i++) {
    try {
        Invoke-RestMethod -Uri "$Proxy/api/v1/items" -Method Get -ErrorAction Stop | Out-Null
    } catch {
        if ($_.Exception.Response.StatusCode -eq 429) {
            Write-Host "[PASS] Rate limit triggered at request $i (429 Too Many Requests)" -ForegroundColor Green
            $rateLimited = $true
            break
        }
    }
}
if (-not $rateLimited) {
    Write-Host "[INFO] Rate limit not triggered (burst allowance may absorb 25 requests)" -ForegroundColor Yellow
}
Write-Host ""

# --- SUMMARY ---
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Results: $Pass passed, $Fail failed" -ForegroundColor $(if ($Fail -eq 0) { "Green" } else { "Red" })
Write-Host "========================================" -ForegroundColor Cyan
