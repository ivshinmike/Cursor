param(
    [string]$BaseUrl = "http://127.0.0.1:5000"
)

$ok = 0
$ko = 0

function Test-Endpoint {
    param(
        [string]$Label,
        [string]$Method,
        [string]$Url,
        [int]$Expected,
        [string]$Body = $null
    )

    $params = @{
        Uri             = $Url
        Method          = $Method
        UseBasicParsing = $true
    }

    if ($Body) {
        $params.ContentType = "application/json; charset=utf-8"
        $params.Body = [System.Text.Encoding]::UTF8.GetBytes($Body)
    }

    $code = 0
    $content = ""

    try {
        $resp = Invoke-WebRequest @params -ErrorAction Stop
        $code = [int]$resp.StatusCode
        $content = $resp.Content
    }
    catch [System.Net.WebException] {
        $response = $_.Exception.Response
        if ($null -ne $response) {
            $code = [int]$response.StatusCode
            $reader = New-Object System.IO.StreamReader($response.GetResponseStream())
            $content = $reader.ReadToEnd()
            $reader.Close()
        }
        else {
            Write-Host ('[ERR]  {0}' -f $Label) -ForegroundColor Yellow
            Write-Host ('       Connection failed: {0}' -f $_.Exception.Message)
            Write-Host
            $script:ko++
            return
        }
    }
    catch {
        Write-Host ('[ERR]  {0}' -f $Label) -ForegroundColor Yellow
        Write-Host ('       {0}' -f $_.Exception.Message)
        Write-Host
        $script:ko++
        return
    }

    if ($code -eq $Expected) {
        Write-Host ('[PASS] {0}  (HTTP {1})' -f $Label, $code) -ForegroundColor Green
        Write-Host ('       {0}' -f $content)
        $script:ok++
    }
    else {
        Write-Host ('[FAIL] {0}  (expected {1}, got {2})' -f $Label, $Expected, $code) -ForegroundColor Red
        Write-Host ('       {0}' -f $content)
        $script:ko++
    }
    Write-Host
}

Write-Host '=== Users API - endpoint tests ===' -ForegroundColor Cyan
Write-Host ('Base URL: {0}' -f $BaseUrl)
Write-Host

Test-Endpoint 'POST /users (create Alice)' 'POST' "$BaseUrl/users" 201 '{"name": "Alice"}'
Test-Endpoint 'POST /users (create Bob)'   'POST' "$BaseUrl/users" 201 '{"name": "Bob"}'
Test-Endpoint 'POST /users (empty name)'   'POST' "$BaseUrl/users" 400 '{"name": ""}'
Test-Endpoint 'POST /users (no body)'      'POST' "$BaseUrl/users" 400
Test-Endpoint 'GET  /users/1 (Alice)'      'GET'  "$BaseUrl/users/1" 200
Test-Endpoint 'GET  /users/2 (Bob)'        'GET'  "$BaseUrl/users/2" 200
Test-Endpoint 'GET  /users/999 (not found)' 'GET' "$BaseUrl/users/999" 404

Write-Host ('=== Results: {0} passed, {1} failed ===' -f $ok, $ko) -ForegroundColor Cyan
exit $ko
